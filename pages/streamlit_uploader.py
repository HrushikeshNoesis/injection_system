#!/usr/bin/env python3
"""
Streamlit File Uploader for Noesis Info
Modern web-based interface for uploading multiple files
Supports both direct file uploads and CSV-based batch uploads
"""

import streamlit as st
import requests
import os
import json
import time
from datetime import datetime
import pandas as pd
from pathlib import Path
import io
import csv

# Page configuration
st.set_page_config(
    page_title="File Uploader - Noesis Info",
    page_icon="📁",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        text-align: center;
        color: #1f77b4;
        margin-bottom: 2rem;
    }
    .success-box {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .error-box {
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .info-box {
        background-color: #d1ecf1;
        border: 1px solid #bee5eb;
        border-radius: 5px;
        padding: 1rem;
        margin: 1rem 0;
    }
    .metric-card {
        background-color: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 10px;
        padding: 1.5rem;
        text-align: center;
        margin: 0.5rem;
    }
    .upload-tabs {
        margin-bottom: 2rem;
    }
    .file-item {
        background-color: #f8f9fa;
        border: 1px solid #dee2e6;
        border-radius: 8px;
        padding: 15px;
        margin: 10px 0;
    }
    .file-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
    }
    .file-name {
        font-weight: bold;
        color: #1f77b4;
    }
    .file-size {
        color: #666;
        font-size: 0.9em;
    }
    .prompt-input {
        margin-top: 10px;
    }
</style>
""", unsafe_allow_html=True)

class StreamlitUploader:
    def __init__(self):
        # API Configuration
        self.api_url = "https://staging-bot.noesisinfo.co.in/upload/handle"
        self.api_token = "S5YsHxmjsBx98ZpExFco"
        self.bearer_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJmcmVzaCI6ZmFsc2UsImlhdCI6MTc1NTg0NzA4NywianRpIjoiMWFmMzIwYmQtYjNlZS00MjgwLTlhNTItMWZlYThhYjk5NjQ4IiwidHlwZSI6ImFjY2VzcyIsInN1YiI6IjY2YWI2ZDY2NmFhZTMxOTRjZjllMTYyZCIsIm5iZiI6MTc1NTg0NzA4NywiY3NyZiI6ImRjNjU3NDRiLTFmZWMtNDk2YS04NDA1LThiZjk5ZDYwMzY1MiIsImV4cCI6MTc1NTg3MjI4N30.Jc9jvK3A_VvNGuPeM2bCpZAEfjjkKPwc1LB7btJ42o4"
        
        # Initialize session state
        if 'upload_results' not in st.session_state:
            st.session_state.upload_results = []
        if 'uploading' not in st.session_state:
            st.session_state.uploading = False
        if 'start_time' not in st.session_state:
            st.session_state.start_time = None
        if 'csv_data' not in st.session_state:
            st.session_state.csv_data = None
        if 'file_prompts' not in st.session_state:
            st.session_state.file_prompts = {}
    
    def get_headers(self):
        """Get the required headers for the API request"""
        return {
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'en-GB,en-US;q=0.9,en;q=0.8',
            'Api-token': self.api_token,
            'Authorization': f'Bearer {self.bearer_token}',
            'Connection': 'keep-alive',
            'Origin': 'https://staging-creator.noesisinfo.co.in',
            'Referer': 'https://staging-creator.noesisinfo.co.in/',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-site',
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/139.0.0.0 Safari/537.36'
        }
    
    def upload_single_file(self, uploaded_file, field_value, ref_id, ref_value, caption=None):
        """Upload a single file and return the result"""
        try:
            # Prepare file data
            files = {'files': (uploaded_file.name, uploaded_file.getvalue(), 'application/octet-stream')}
            
            # Use provided caption or default
            if caption:
                file_info = {"caption": caption}
            else:
                file_info = {"caption": f"Uploaded via Streamlit app"}
            
            data = {
                'field': field_value,
                'refId': ref_id,
                'fileInfo': json.dumps(file_info),
                'ref': ref_value
            }
            
            # Make request
            start_time = time.time()
            response = requests.post(
                self.api_url, 
                files=files, 
                data=data, 
                headers=self.get_headers(), 
                timeout=60
            )
            end_time = time.time()
            
            # Process response
            if response.status_code == 200:
                return {
                    'file': uploaded_file.name,
                    'status': 'Success',
                    'time': f"{end_time - start_time:.2f}s",
                    'response': f"Status: {response.status_code}",
                    'size': f"{len(uploaded_file.getvalue()) / 1024:.1f} KB",
                    'caption': caption or "Default caption"
                }
            else:
                return {
                    'file': uploaded_file.name,
                    'status': 'Failed',
                    'time': f"{end_time - start_time:.2f}s",
                    'response': f"Status: {response.status_code} - {response.text[:100]}",
                    'size': f"{len(uploaded_file.getvalue()) / 1024:.1f} KB",
                    'caption': caption or "Default caption"
                }
                
        except Exception as e:
            return {
                'file': uploaded_file.name,
                'status': 'Error',
                'time': 'N/A',
                'response': str(e)[:100],
                'size': f"{len(uploaded_file.getvalue()) / 1024:.1f} KB",
                'caption': caption or "Default caption"
            }
    
    def parse_csv_upload(self, csv_file):
        """Parse CSV file with the specified format"""
        try:
            # Read CSV content
            csv_content = csv_file.read().decode('utf-8')
            csv_file.seek(0)  # Reset file pointer
            
            # Parse CSV
            df = pd.read_csv(io.StringIO(csv_content))
            
            # Validate required columns
            required_columns = ['Caption', 'File_path']
            if not all(col in df.columns for col in required_columns):
                st.error("❌ CSV must contain 'Caption' and 'File_path' columns")
                return None
            
            # Convert to list of dictionaries
            files_data = []
            for _, row in df.iterrows():
                files_data.append({
                    'Caption': str(row['Caption']),
                    'File_path': str(row['File_path'])
                })
            
            return files_data
            
        except Exception as e:
            st.error(f"❌ Error parsing CSV: {str(e)}")
            return None
    
    def upload_from_csv(self, csv_data, field_value, ref_id, ref_value):
        """Upload files based on CSV data"""
        results = []
        total_files = len(csv_data)
        
        # Progress tracking
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        successful = 0
        failed = 0
        
        for i, file_info in enumerate(csv_data):
            if not st.session_state.uploading:
                break
            
            caption = file_info['Caption']
            file_path = file_info['File_path']
            
            # Update progress
            progress = (i + 1) / total_files
            progress_bar.progress(progress)
            status_text.text(f"Uploading {i+1}/{total_files}: {os.path.basename(file_path)}")
            
            try:
                # Check if file exists
                if not os.path.exists(file_path):
                    result = {
                        'file': os.path.basename(file_path),
                        'status': 'Error',
                        'time': 'N/A',
                        'response': 'File not found',
                        'size': 'N/A',
                        'caption': caption
                    }
                    failed += 1
                else:
                    # Read file and create upload object
                    with open(file_path, 'rb') as f:
                        file_content = f.read()
                        file_name = os.path.basename(file_path)
                        
                        # Create a file-like object for upload
                        class FileWrapper:
                            def __init__(self, content, name):
                                self.content = content
                                self.name = name
                            
                            def getvalue(self):
                                return self.content
                        
                        file_obj = FileWrapper(file_content, file_name)
                        
                        # Upload file
                        result = self.upload_single_file(file_obj, field_value, ref_id, ref_value, caption)
                        
                        if result['status'] == 'Success':
                            successful += 1
                        else:
                            failed += 1
                
                results.append(result)
                
                # Show immediate result
                if result['status'] == 'Success':
                    st.success(f"✅ {os.path.basename(file_path)} - Success ({result['time']})")
                else:
                    st.error(f"❌ {os.path.basename(file_path)} - {result['status']} ({result['time']})")
                
            except Exception as e:
                result = {
                    'file': os.path.basename(file_path),
                    'status': 'Error',
                    'time': 'N/A',
                    'response': str(e)[:100],
                    'size': 'N/A',
                    'caption': caption
                }
                results.append(result)
                failed += 1
                st.error(f"❌ {os.path.basename(file_path)} - Error: {str(e)[:50]}")
        
        # Upload complete
        progress_bar.progress(1.0)
        status_text.text("Upload completed!")
        
        if successful + failed > 0:
            st.balloons()
            st.success(f"🎉 Upload completed! Success: {successful}, Failed: {failed}")
        
        return results
    
    def run(self):
        #  # Sidebar for settings
        # if st.sidebar.button("📊 Go to Dashboard"):
        #  st.switch_page("main.py")
        # """Main application"""
        # Header
        st.markdown('<h1 class="main-header">📁 File Uploader</h1>', unsafe_allow_html=True)
        st.markdown("### Upload files to Noesis Info staging server")
        
        
        
       
        with st.sidebar:
            st.header("⚙️ Upload Settings")
            
            field_value = st.text_input("Field", value="Brain", help="Field value for the upload")
            ref_id = st.text_input("Ref ID", value="37", help="Reference ID")
            ref_value = st.text_input("Ref", value="api::knowledge-base.knowledge-base", help="Reference value")
            
            st.markdown("---")
            
            # API Configuration
            with st.expander("🔑 API Configuration", expanded=False):
                api_url = st.text_input(
                    "API URL",
                    value=self.api_url,
                    help="The endpoint URL for file uploads"
                )
                
                api_token = st.text_input(
                    "API Token",
                    value=self.api_token,
                    type="password",
                    help="The API token for authentication"
                )
                
                bearer_token = st.text_area(
                    "Bearer Token",
                    value=self.bearer_token,
                    height=100,
                    help="The JWT Bearer token for authorization"
                )
                
                # Update configuration if changed
                if api_url != self.api_url:
                    self.api_url = api_url
                if api_token != self.api_token:
                    self.api_token = api_token
                if bearer_token != self.bearer_token:
                    self.bearer_token = bearer_token
            
            st.markdown("---")
            st.markdown("### 📊 API Info")
            st.info(f"**Endpoint:** {self.api_url}")
            st.info(f"**API Token:** {self.api_token[:10]}...")
            st.info(f"**Bearer Token:** {self.bearer_token[:20]}...")
            
            st.markdown("---")
            st.markdown("### 📖 Instructions")
            st.markdown("""
            **Direct Upload:**
            1. Select files directly from your computer
            2. Add custom prompts/captions for each file
            3. Click "Start Upload" to begin
            
            **CSV Batch Upload:**
            1. Upload a CSV with Caption and File_path columns
            2. CSV should contain local file paths and captions
            3. Click "Upload from CSV" to process all files
            """)
        
        # Main content area with tabs
        tab1, tab2 = st.tabs(["📁 Direct File Upload", "📋 CSV Batch Upload"])
        
        with tab1:
            st.header("📂 Direct File Selection")
            
            # File uploader
            uploaded_files = st.file_uploader(
                "Choose files to upload",
                accept_multiple_files=True,
                type=['txt', 'pdf', 'doc', 'docx', 'rtf', 'jpg', 'jpeg', 'png', 'gif', 'zip', 'rar', 'py', 'js', 'html', 'css', 'java', 'cpp', 'c'],
                help="Select multiple files to upload. Supported formats: documents, images, archives, code files, and more."
            )
            
            if uploaded_files:
                st.success(f"✅ {len(uploaded_files)} file(s) selected")
                
                # File list with prompts
                st.subheader("📝 File Details & Prompts")
                
                for i, file in enumerate(uploaded_files):
                    file_key = f"{file.name}_{i}"
                    
                    # Create a container for each file
                    with st.container():
                        col1, col2 = st.columns([3, 1])
                        
                        with col1:
                            st.markdown(f"""
                            <div class="file-item">
                                <div class="file-header">
                                    <span class="file-name">{file.name}</span>
                                    <span class="file-size">{len(file.getvalue()) / 1024:.1f} KB</span>
                                </div>
                                <div class="file-size">Type: {file.type or 'Unknown'}</div>
                            </div>
                            """, unsafe_allow_html=True)
                        
                        with col2:
                            # Remove file button
                            if st.button("🗑️", key=f"remove_{file_key}", help="Remove this file"):
                                uploaded_files = [f for f in uploaded_files if f != file]
                                st.rerun()
                    
                    # Prompt input for each file
                    default_prompt = st.session_state.file_prompts.get(file_key, f"Uploaded via Streamlit app")
                    prompt = st.text_input(
                        f"📝 Prompt/Caption for: {file.name}",
                        value=default_prompt,
                        key=f"prompt_{file_key}",
                        help="Enter a custom description or prompt for this file",
                        placeholder="Enter your custom prompt here..."
                    )
                    
                    # Store prompt in session state
                    st.session_state.file_prompts[file_key] = prompt
                    
                    st.markdown("---")
                
                # Upload control
                col1, col2 = st.columns([1, 1])
                with col1:
                    if not st.session_state.uploading:
                        if st.button("🚀 Start Upload", type="primary", use_container_width=True):
                            st.session_state.uploading = True
                            st.session_state.start_time = time.time()
                            st.session_state.upload_results = []
                            st.rerun()
                
                with col2:
                    if st.session_state.uploading:
                        if st.button("⏹️ Stop Upload", type="secondary", use_container_width=True):
                            st.session_state.uploading = False
                            st.rerun()
                
                # Upload progress and results
                if st.session_state.uploading and uploaded_files:
                    st.header("📤 Upload Progress")
                    
                    # Progress bar
                    progress_bar = st.progress(0)
                    status_text = st.empty()
                    
                    # Upload files
                    total_files = len(uploaded_files)
                    successful = 0
                    failed = 0
                    
                    for i, uploaded_file in enumerate(uploaded_files):
                        if not st.session_state.uploading:
                            break
                        
                        # Get prompt for this file
                        file_key = f"{uploaded_file.name}_{i}"
                        caption = st.session_state.file_prompts.get(file_key, f"Uploaded via Streamlit app")
                        
                        # Update progress
                        progress = (i + 1) / total_files
                        progress_bar.progress(progress)
                        status_text.text(f"Uploading {i+1}/{total_files}: {uploaded_file.name}")
                        
                        # Upload file
                        result = self.upload_single_file(uploaded_file, field_value, ref_id, ref_value, caption)
                        st.session_state.upload_results.append(result)
                        
                        # Update counters
                        if result['status'] == 'Success':
                            successful += 1
                        else:
                            failed += 1
                        
                        # Show immediate result
                        if result['status'] == 'Success':
                            st.success(f"✅ {uploaded_file.name} - Success ({result['time']}) - Caption: {caption}")
                        else:
                            st.error(f"❌ {uploaded_file.name} - {result['status']} ({result['time']}) - Caption: {caption}")
                    
                    # Upload complete
                    st.session_state.uploading = False
                    progress_bar.progress(1.0)
                    status_text.text("Upload completed!")
                    
                    # Show completion message
                    if successful + failed > 0:
                        st.balloons()
                        st.success(f"🎉 Upload completed! Success: {successful}, Failed: {failed}")
                    
                    st.rerun()
        
        with tab2:
            st.header("📋 CSV Batch Upload")
            st.markdown("""
            **CSV Format Required:**
            Your CSV should have these columns:
            - `Caption`: The caption for each file
            - `File_path`: Full local path to the file
            
            **Example:**
            ```csv
            Caption,File_path
            "This is a test file","/path/to/file1.pdf"
            "Another test file","/path/to/file2.docx"
            ```
            """)
            
            # CSV uploader
            csv_file = st.file_uploader(
                "Upload CSV file with file information",
                type=['csv'],
                help="Upload a CSV file containing Caption and File_path columns"
            )
            
            if csv_file:
                st.success("✅ CSV file uploaded successfully!")
                
                # Parse CSV
                csv_data = self.parse_csv_upload(csv_file)
                if csv_data:
                    st.session_state.csv_data = csv_data
                    
                    # Show CSV preview
                    st.subheader("📊 CSV Preview")
                    df_preview = pd.DataFrame(csv_data)
                    st.dataframe(df_preview, use_container_width=True)
                    
                    st.info(f"📁 Found {len(csv_data)} files to upload")
                    
                    # Upload control for CSV
                    col1, col2 = st.columns([1, 1])
                    with col1:
                        if not st.session_state.uploading:
                            if st.button("🚀 Upload from CSV", type="primary", use_container_width=True):
                                st.session_state.uploading = True
                                st.session_state.start_time = time.time()
                                st.session_state.upload_results = []
                                st.rerun()
                    
                    with col2:
                        if st.session_state.uploading:
                            if st.button("⏹️ Stop Upload", type="secondary", use_container_width=True):
                                st.session_state.uploading = False
                                st.rerun()
                    
                    # Upload progress for CSV
                    if st.session_state.uploading and csv_data:
                        st.header("📤 CSV Upload Progress")
                        
                        # Upload files from CSV
                        results = self.upload_from_csv(csv_data, field_value, ref_id, ref_value)
                        st.session_state.upload_results = results
                        st.session_state.uploading = False
                        st.rerun()
        
        # Results section (shared between both tabs)
        if st.session_state.upload_results:
            st.header("📊 Upload Results")
            
            # Statistics cards
            col1, col2, col3, col4 = st.columns(4)
            
            total_files = len(st.session_state.upload_results)
            successful = sum(1 for r in st.session_state.upload_results if r['status'] == 'Success')
            failed = total_files - successful
            
            with col1:
                st.metric("Total Files", total_files)
            
            with col2:
                st.metric("Successful", successful, delta=f"+{successful}")
            
            with col3:
                st.metric("Failed", failed, delta=f"-{failed}")
            
            with col4:
                if total_files > 0:
                    success_rate = (successful / total_files) * 100
                    st.metric("Success Rate", f"{success_rate:.1f}%")
                else:
                    st.metric("Success Rate", "0%")
            
            # Results table
            if st.session_state.upload_results:
                df = pd.DataFrame(st.session_state.upload_results)
                
                # Color code the status column
                def color_status(val):
                    if val == 'Success':
                        return 'background-color: #d4edda'
                    elif val == 'Failed':
                        return 'background-color: #f8d7da'
                    else:
                        return 'background-color: #fff3cd'
                
                styled_df = df.style.applymap(color_status, subset=['status'])
                st.dataframe(styled_df, use_container_width=True)
                
                # Download results
                csv = df.to_csv(index=False)
                st.download_button(
                    label="📥 Download Results CSV",
                    data=csv,
                    file_name=f"upload_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
            
            # Clear results button
            if st.button("🗑️ Clear Results"):
                st.session_state.upload_results = []
                st.rerun()
        
        # Footer
        st.markdown("---")
        st.markdown("""
        <div style='text-align: center; color: #666;'>
            <p>File Uploader for Noesis Info | Built with Streamlit</p>
            <p>Upload your files with confidence and track progress in real-time</p>
        </div>
        """, unsafe_allow_html=True)

def main():
    """Main function"""
    try:
        uploader = StreamlitUploader()
        uploader.run()
    except Exception as e:
        st.error(f"Application error: {str(e)}")
        st.exception(e)

if __name__ == "__main__":
    main()
