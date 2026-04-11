import streamlit as st
from openai import OpenAI
import openai
import re
import traceback
import sys

# =========================
# 1. CẤU HÌNH API
# =========================
try:
    API_KEY = st.secrets["OPENAI_API_KEY"]
except Exception:
    API_KEY = ""

if not API_KEY or API_KEY.startswith("sk-xxx"):
    st.error("Chưa cấu hình OPENAI_API_KEY trong Streamlit Secrets.")
    st.stop()

client = OpenAI(api_key=API_KEY)

st.set_page_config(page_title="AI THCS Tăng Bạt Hổ", layout="wide")

# =========================
# 2. CSS GIAO DIỆN
# =========================
st.markdown("""
    <style>
    .user-box {
        background-color: #f0f2f6;
        padding: 15px;
        border-radius: 10px;
        margin: 10px 0;
        border-left: 5px solid #2196F3;
    }
    .ai-box {
        background-color: #ffffff;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #ddd;
        margin: 10px 0;
        border-left: 5px solid #4CAF50;
    }
    </style>
""", unsafe_allow_html=True)

# =========================
# 3. SESSION STATE
# =========================
if "messages" not in st.session_state:
    st.session_state["messages"] = []

if "assistant_id" not in st.session_state:
    st.session_state["assistant_id"] = None

if "thread_id" not in st.session_state:
    st.session_state["thread_id"] = None

if "vector_store_id" not in st.session_state:
    st.session_state["vector_store_id"] = None

if "last_input" not in st.session_state:
    st.session_state["last_input"] = ""

# =========================
# 4. HÀM HIỂN THỊ THÔNG MINH
# =========================
def smart_display(text):
    clean_text = re.sub(r'【.*?】', '', text)
    keyword_match = re.search(r'IMAGE_KEYWORD:\s*([\w_]+)', clean_text)

    final_text = clean_text.split("IMAGE_KEYWORD:")[0].strip()
    st.markdown(final_text)

    if keyword_match:
        keyword = keyword_match.group(1)
        img_url = f"https://image.pollinations.ai/prompt/{keyword}?width=800&height=500&nologo=true"
        st.image(img_url, caption=f"Hình ảnh minh họa: {keyword}")

# =========================
# 5. TIÊU ĐỀ
# =========================
st.title("🏫 Hệ Thống Trợ Lý Học Tập")
st.caption("Trường THCS Tăng Bạt Hổ | Hỗ trợ tài liệu & kiến thức tổng hợp")

# =========================
# 6. THÔNG TIN DEBUG
# =========================
with st.expander("Thông tin hệ thống"):
    st.write("Python:", sys.version)
    st.write("OpenAI package version:", openai.__version__)
    st.write("Assistant ID:", st.session_state["assistant_id"])
    st.write("Thread ID:", st.session_state["thread_id"])
    st.write("Vector Store ID:", st.session_state["vector_store_id"])

# =========================
# 7. SIDEBAR
# =========================
with st.sidebar:
    st.header("📂 Quản lý")
    uploaded_file = st.file_uploader("Tải tài liệu giảng dạy", type=["pdf", "txt", "docx"])

    if uploaded_file and st.session_state["assistant_id"] is None:
        with st.spinner("Đang nạp tri thức..."):
            try:
                st.write("Đang upload file...")

                file_obj = client.files.create(
                    file=uploaded_file,
                    purpose="assistants"
                )
                st.write("File ID:", file_obj.id)

                instruction_prompt = """
Bạn là AI hỗ trợ học tập của trường THCS Tăng Bạt Hổ.

NHIỆM VỤ:
1. ƯU TIÊN FILE: Nếu có tài liệu, tìm trong đó trước. Bắt đầu bằng "[Theo tài liệu]:".
2. KIẾN THỨC MẠNG: Nếu tài liệu không có thông tin, hãy dùng kiến thức tổng hợp của bạn để giải đáp chi tiết. Bắt đầu bằng "[Ngoài tài liệu]:".
3. HÌNH ẢNH: Luôn kết thúc bằng dòng 'IMAGE_KEYWORD: [từ khóa tiếng Anh]' để minh họa.
"""

                st.write("Đang tạo vector store...")
                v_store = client.vector_stores.create(name="SchoolData")
                st.session_state["vector_store_id"] = v_store.id
                st.write("Vector Store ID:", v_store.id)

                st.write("Đang đưa file vào vector store...")
                batch = client.vector_stores.file_batches.create_and_poll(
                    vector_store_id=v_store.id,
                    file_ids=[file_obj.id],
                )
                st.write("Batch status:", getattr(batch, "status", "Không rõ"))

                st.write("Đang tạo assistant...")
                assist = client.beta.assistants.create(
                    name="Assistant",
                    instructions=instruction_prompt,
                    tools=[{"type": "file_search"}],
                    tool_resources={
                        "file_search": {
                            "vector_store_ids": [v_store.id]
                        }
                    },
                    model="gpt-4o"
                )

                st.session_state["assistant_id"] = assist.id
                st.session_state["thread_id"] = None
                st.success("Tài liệu đã sẵn sàng!")

            except Exception as e:
                st.error(f"Lỗi hệ thống: {repr(e)}")
                st.code(traceback.format_exc())

    if st.button("Sử dụng chế độ Kiến thức mạng"):
        try:
            assist = client.beta.assistants.create(
                name="General Assistant",
                instructions="""
Bạn là AI hỗ trợ học tập.
Hãy dùng kiến thức của bạn để trả lời dễ hiểu, phù hợp học sinh.
Cuối câu trả lời luôn ghi:
IMAGE_KEYWORD: [từ khóa tiếng Anh]
""",
                model="gpt-4o"
            )
            st.session_state["assistant_id"] = assist.id
            st.session_state["thread_id"] = None
            st.success("Đã tạo chế độ Kiến thức mạng!")
        except Exception as e:
            st.error(f"Lỗi tạo assistant: {repr(e)}")
            st.code(traceback.format_exc())

    if st.button("Xóa hội thoại"):
        st.session_state["messages"] = []
        st.session_state["thread_id"] = None
        st.session_state["last_input"] = ""
        st.rerun()

# =========================
# 8. HIỂN THỊ HỘI THOẠI
# =========================
for m in st.session_state["messages"]:
    if m["role"] == "user":
        st.markdown(
            f'<div class="user-box"><b>🧑‍🎓 Học sinh:</b><br>{m["content"]}</div>',
            unsafe_allow_html=True
        )
    else:
        st.markdown("**🤖 AI Trả lời:**")
        with st.container():
            smart_display(m["content"])
        st.markdown("---")

# =========================
# 9. KHUNG NHẬP CÂU HỎI
# =========================
user_input = st.text_input("Học sinh muốn hỏi gì thầy cô nào?", key="input_text")

if st.button("Gửi câu hỏi"):
    if not user_input.strip():
        st.warning("Bạn chưa nhập câu hỏi.")
    elif not st.session_state["assistant_id"]:
        st.warning("Bạn cần tải tài liệu hoặc bấm chế độ Kiến thức mạng trước.")
    else:
        st.session_state["last_input"] = user_input
        st.session_state["messages"].append({"role": "user", "content": user_input})

        with st.spinner("Đang tìm câu trả lời..."):
            try:
                # Tạo thread 1 lần, các câu sau dùng lại để giữ ngữ cảnh
                if st.session_state["thread_id"] is None:
                    thread = client.beta.threads.create()
                    st.session_state["thread_id"] = thread.id
                    st.write("Đã tạo thread mới:", thread.id)

                # Thêm message vào thread hiện có
                client.beta.threads.messages.create(
                    thread_id=st.session_state["thread_id"],
                    role="user",
                    content=user_input
                )

                # Chạy assistant
                run = client.beta.threads.runs.create_and_poll(
                    thread_id=st.session_state["thread_id"],
                    assistant_id=st.session_state["assistant_id"]
                )

                st.write("Run status:", run.status)

                if run.status == "completed":
                    messages = client.beta.threads.messages.list(
                        thread_id=st.session_state["thread_id"]
                    )

                    ans = None
                    for msg in messages.data:
                        if msg.role == "assistant":
                            try:
                                ans = msg.content[0].text.value
                                break
                            except Exception:
                                continue

                    if ans:
                        st.session_state["messages"].append({
                            "role": "assistant",
                            "content": ans
                        })
                        st.rerun()
                    else:
                        st.error("Không đọc được nội dung trả lời từ assistant.")
                        st.write(messages)

                else:
                    st.error(f"Run không hoàn tất. Trạng thái: {run.status}")
                    st.write(run)

            except Exception as e:
                st.error(f"Lỗi kết nối AI: {repr(e)}")
                st.code(traceback.format_exc())
