import streamlit as st
import requests
from PIL import Image
from io import BytesIO
import time
import json

BACKEND_URL = "http://127.0.0.1:8011"

def main():
    st.set_page_config(page_title="Document Verification System", layout="wide")
    
    st.title("📄 Document Verification System")
    
    try:
        response = requests.get(f"{BACKEND_URL}/health", timeout=5)
        if response.status_code != 200:
            st.error(f"Backend error: {response.status_code}")
            return
    except Exception as e:
        st.error(f"❌ Cannot connect to backend: {str(e)}")
        return
    
    tab1 = st.tabs(["Document Upload"])[0]
    
    with tab1:
        # Removed st.header("Document Upload & Verification")
        
        uploaded_file = st.file_uploader(
            "Choose a document file",
            type=["jpg", "jpeg", "png", "txt", "pdf"],
            help="Supported formats: PDF, JPG, JPEG, PNG, TXT (PDF max 25MB, others 10MB)"
        )
        
        if uploaded_file is not None:
            file_size = len(uploaded_file.getvalue())
            file_ext = uploaded_file.name.split(".")[-1].lower()
            max_size = 25 * 1024 * 1024 if file_ext == "pdf" else 10 * 1024 * 1024
            
            # Removed st.info for file name and size
            # Removed st.image or st.info for PDF notice
            if file_size > max_size:
                st.error(f"❌ File too large! Maximum size is {max_size//(1024*1024)}MB")
                return
            
            if st.button("Verify", type="primary"):
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                try:
                    progress_bar.progress(10)
                    status_text.text("📤 Uploading file...")
                    
                    files = {
                        "file": (uploaded_file.name, uploaded_file.getvalue(), uploaded_file.type)
                    }
                    
                    progress_bar.progress(30)
                    status_text.text("🤖 Processing with AI (this may take 1–3 minutes)...")
                    timeout = 300 if file_ext == "pdf" else 180
                    
                    response = requests.post(
                        f"{BACKEND_URL}/upload/",
                        files=files,
                        timeout=timeout
                    )
                    
                    progress_bar.progress(90)
                    status_text.text("💾 Saving results...")
                    
                    if response.status_code == 200:
                        result = response.json()
                        
                        progress_bar.progress(100)
                        status_text.text("✅ Processing complete!")
                        time.sleep(1)
                        progress_bar.empty()
                        status_text.empty()
                        
                        st.success("🎉 Document processed successfully!")
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.subheader("📝 Extracted Text:")
                            if result.get("document", {}).get("extracted_text"):
                                st.text_area(
                                    "Extracted Text", 
                                    result["document"]["extracted_text"], 
                                    height=300,
                                    label_visibility="collapsed"
                                )
                                
                            else:
                                st.warning("No text was extracted from the file.")
                        
                        with col2:
                            st.subheader("🔍 Verification Results")
                            if result.get("verification_result"):
                                verification = result["verification_result"]
                                
                                # Determine the verification status
                                if verification.get("verified"):
                                    if verification.get("is_valid"):
                                        st.success("✅ Document Verified")
                                    else:
                                        st.warning("⚠️ Document Verified but Expired")
                                else:
                                    # Find which fields didn't match
                                    mismatched_fields = []
                                    details = verification.get("details", {})
                                    for field, data in details.items():
                                        if isinstance(data, dict) and data.get("match") is False:
                                            mismatched_fields.append(field)
                                    
                                    if mismatched_fields:
                                        st.error(f"❌ Document Unverified because {', '.join(mismatched_fields)} fields don't match")
                                    else:
                                        st.error("❌ Document Unverified (unknown reason)")
                                
                                # Optional: Add a button to show full details if needed
                                with st.expander("Show full verification details"):
                                    st.json(verification)
                            else:
                                st.warning("No verification results available")
                        
                        
                    
                    else:
                        progress_bar.empty()
                        status_text.empty()
                        error_detail = "Unknown error"
                        try:
                            error_response = response.json()
                            error_detail = error_response.get('detail', error_detail)
                        except:
                            error_detail = response.text if response.text else f"HTTP {response.status_code}"
                        st.error(f"❌ Backend error: {error_detail}")
                    
                except requests.exceptions.Timeout:
                    progress_bar.empty()
                    status_text.empty()
                    st.error("⏱️ Request timed out. The file might be too large or complex. Please try with a smaller file.")
                    
                except requests.exceptions.ConnectionError:
                    progress_bar.empty()
                    status_text.empty()
                    st.error("🔌 Connection error. Please make sure the backend server is running.")
                    
                except requests.exceptions.RequestException as e:
                    progress_bar.empty()
                    status_text.empty()
                    st.error(f"🌐 Network error: {str(e)}")
                    
                except Exception as e:
                    progress_bar.empty()
                    status_text.empty()
                    st.error(f"❌ Unexpected error: {str(e)}")

if __name__ == "__main__":
    main()
