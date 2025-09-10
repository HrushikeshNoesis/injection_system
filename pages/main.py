import streamlit as st
import tempfile
import os
import re
from pathlib import Path
from llama_index.readers.file import PyMuPDFReader
from pydub import AudioSegment
import whisper
from newspaper import Article
import yt_dlp
import fitz
import pytesseract
from pdf2image import convert_from_path

# ---------- Helper Functions ----------

def clean_text(text):
    """Remove extra spaces and newlines"""
    text = re.sub(r'\s+', ' ', text) 
    return text.strip()


def process_pdf(pdf_file):
    with st.spinner("📄 Extracting text from PDF..."):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(pdf_file.read())
            tmp_path = tmp.name

        pdf_doc = fitz.open(tmp_path)
        text_chunks = []

        for page_num in range(len(pdf_doc)):
            page = pdf_doc[page_num]
            text = page.get_text("text").strip()

            # If little or no text, or suspicious encoding → OCR
            if not text or len(text) < 20:
                pix = page.get_pixmap(dpi=300)  # better OCR quality
                img_temp = tempfile.NamedTemporaryFile(delete=False, suffix=".png").name
                pix.save(img_temp)
                ocr_text = pytesseract.image_to_string(img_temp)
                os.remove(img_temp)
                text_chunks.append(ocr_text.strip())
            else:
                text_chunks.append(text)

        pdf_doc.close()
        os.remove(tmp_path)

    return clean_text("\n\n".join(text_chunks))  # keep paragraph separation
    with st.spinner("📄 Extracting text from PDF..."):
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(pdf_file.read())
            tmp_path = tmp.name

        text_chunks = []
        pdf_doc = fitz.open(tmp_path)

        # Pre-load all images for OCR in one go (avoids re-opening the PDF repeatedly)
        ocr_pages_needed = [
            page.number + 1
            for page in pdf_doc
            if not page.get_text("text").strip()
        ]

        ocr_images = {}
        if ocr_pages_needed:
            images = convert_from_path(tmp_path, first_page=min(ocr_pages_needed), last_page=max(ocr_pages_needed))
            for idx, img in zip(ocr_pages_needed, images):
                ocr_images[idx] = img

        # Process each page
        for page in pdf_doc:
            page_num = page.number + 1
            text = page.get_text("text").strip()

            if text:
                text_chunks.append(text)
            elif page_num in ocr_images:
                ocr_text = pytesseract.image_to_string(ocr_images[page_num])
                text_chunks.append(ocr_text)

        pdf_doc.close()
        os.remove(tmp_path)
                                                                                                                            
    return clean_text(" ".join(text_chunks))
def build_timestamped_transcript(result):
    """Convert Whisper segments into a [MM:SS] transcript with 5-second grouping"""
    transcript_lines = []
    last_time_marker = 0
    buffer_text = ""

    for seg in result["segments"]:
        start_time = int(seg["start"])
        if start_time >= last_time_marker + 5:
            if buffer_text.strip():
                timestamp_str = f"[{last_time_marker//60:02d}:{last_time_marker%60:02d}]"
                transcript_lines.append(f"{timestamp_str} {buffer_text.strip()}")
            buffer_text = seg["text"]
            last_time_marker = (start_time // 5) * 5
        else:
            buffer_text += " " + seg["text"]

    if buffer_text.strip():
        timestamp_str = f"[{last_time_marker//60:02d}:{last_time_marker%60:02d}]"
        transcript_lines.append(f"{timestamp_str} {buffer_text.strip()}")

    return "\n".join(transcript_lines)

def process_audio_video(file, is_video=False):
    with st.spinner("🎙 Processing audio/video with Whisper..."):
        temp_input = tempfile.NamedTemporaryFile(delete=False).name
        with open(temp_input, "wb") as f:
            f.write(file.read())

        if is_video:
            audio_path = tempfile.NamedTemporaryFile(delete=False, suffix=".wav").name
            AudioSegment.from_file(temp_input).export(audio_path, format="wav")
        else:
            audio_path = temp_input

        model = whisper.load_model("base")
        result = model.transcribe(audio_path)

        text = build_timestamped_transcript(result)

        os.remove(temp_input)
        if is_video:
            os.remove(audio_path)

    return text

def process_article(url):
    with st.spinner("📰 Fetching and parsing article..."):
        article = Article(url)
        article.download()
        article.parse()
    return clean_text(article.text)

def process_video_url(url):
    with st.spinner("⬇️ Downloading video and extracting audio..."):
        temp_dir = tempfile.mkdtemp()
        ydl_opts = {
            'outtmpl': os.path.join(temp_dir, 'downloaded.%(ext)s'),
            'format': 'bestaudio/best',
            'quiet': True,
            'progress_hooks': [lambda d: show_download_progress(d)],
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            downloaded_file = ydl.prepare_filename(info)

    with st.spinner("🎙 Transcribing audio..."):
        audio_path = os.path.join(temp_dir, "audio.wav")
        AudioSegment.from_file(downloaded_file).export(audio_path, format="wav")
        model = whisper.load_model("base")
        result = model.transcribe(audio_path)

        text = build_timestamped_transcript(result)

    return text

# Progress bar for yt-dlp downloads
def show_download_progress(d):
    if d['status'] == 'downloading':
        total = d.get('total_bytes') or d.get('total_bytes_estimate')
        downloaded = d.get('downloaded_bytes', 0)
        if total:
            percent = int(downloaded / total * 100)
            st.session_state.download_progress = percent

def save_text_file(text):
    temp_txt = tempfile.NamedTemporaryFile(delete=False, suffix=".txt").name
    with open(temp_txt, "w", encoding="utf-8") as f:
        f.write(text)
    return temp_txt

def strip_html_tags(text):
    return re.sub(r'<.*?>', '', text)

def format_transcript(transcript):
    """Convert [MM:SS] transcript into styled HTML blocks"""
    pattern = r"\[(\d{2}:\d{2})\]"
    parts = re.split(pattern, transcript)

    formatted_blocks = []
    for i in range(1, len(parts), 2):
        timestamp = parts[i]
        text = parts[i+1].strip()
        block_html = f"""
        <div style='margin-bottom:15px;'>
            <div style='color:#ffcc00; font-weight:bold; font-size:14px;'>⏱ {timestamp}</div>
            <div style='margin-left:10px; font-size:15px; line-height:1.5;'>{text}</div>
        </div>
        """
        formatted_blocks.append(block_html)
    return "\n".join(formatted_blocks)

# ---------- Streamlit UI ----------

st.title("📄 Multi-Source Text Extractor with Progress & Timestamps")

if 'download_progress' not in st.session_state:
    st.session_state.download_progress = 0

option = st.selectbox(
    "Choose input type",
    ["PDF", "Audio", "Video", "YouTube / Instagram URL", "Article URL"]
)

extracted_text = None

if option == "PDF":
    uploaded_pdf = st.file_uploader("Upload PDF file", type=["pdf"])
    if uploaded_pdf and st.button("Process PDF"):
        extracted_text = process_pdf(uploaded_pdf)

elif option == "Audio":
    uploaded_audio = st.file_uploader("Upload Audio file", type=["mp3", "wav", "m4a"])
    if uploaded_audio and st.button("Process Audio"):
        extracted_text = process_audio_video(uploaded_audio, is_video=False)

elif option == "Video":
    uploaded_video = st.file_uploader("Upload Video file", type=["mp4", "mov", "avi", "mkv"])
    if uploaded_video and st.button("Process Video"):
        extracted_text = process_audio_video(uploaded_video, is_video=True)

elif option == "YouTube / Instagram URL":
    video_url = st.text_input("Enter YouTube or Instagram video URL")
    if video_url and st.button("Process Video URL"):
        st.progress(st.session_state.download_progress)
        extracted_text = process_video_url(video_url)

elif option == "Article URL":
    article_url = st.text_input("Enter article URL")
    if article_url and st.button("Process Article"):
        extracted_text = process_article(article_url)

# ---------- Output and Download ----------
if extracted_text:
    st.subheader("📝 Extracted Transcript")

    # Show transcript with timestamps in HTML
    html_transcript = format_transcript(extracted_text)
    st.markdown(html_transcript, unsafe_allow_html=True)

    # Prepare plain text without timestamps for download
    plain_text_no_timestamps = re.sub(r"\[\d{2}:\d{2}\]\s*", "", extracted_text)

    txt_file_path = save_text_file(plain_text_no_timestamps)
    with open(txt_file_path, "rb") as f:
        st.download_button(
            label="📥 Download as TXT",
            data=f,
            file_name="transcript.txt",
            mime="text/plain"
        )
