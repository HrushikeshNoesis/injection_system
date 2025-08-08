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

# ---------- Helper Functions ----------

def clean_text(text):
    """Remove extra spaces and newlines"""
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def process_pdf(pdf_file):
    with st.spinner("📄 Extracting text from PDF..."):
        temp_path = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf").name
        with open(temp_path, "wb") as f:
            f.write(pdf_file.read())

        reader = PyMuPDFReader()
        docs = reader.load(file_path=temp_path)
        text = " ".join([doc.text for doc in docs])
        os.remove(temp_path)
    return clean_text(text)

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
        text = result["text"]

        os.remove(temp_input)
        if is_video:
            os.remove(audio_path)

    return clean_text(text)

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
        text = result["text"]

    return clean_text(text)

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

# ---------- Streamlit UI ----------

st.title("📄 Multi-Source Text Extractor with Progress")

# Initialize session state for progress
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
    st.subheader("Extracted Text")
    st.text_area("Output", extracted_text, height=300)

    txt_file_path = save_text_file(extracted_text)
    with open(txt_file_path, "rb") as f:
        st.download_button(
            label="Download as TXT",
            data=f,
            file_name="output.txt",
            mime="text/plain"
        )
