import streamlit as st
import google.generativeai as genai 
import os
from dotenv import load_dotenv
from PIL import Image
import io

# Load environment variables
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    st.error("Please add your Google API key in the .env file")
    st.stop()

# Configure Google Gemini with the latest model
genai.configure(api_key=api_key)
# Use gemini-1.5-flash (supports images + text and is recommended for most apps)
model = genai.GenerativeModel('gemini-1.5-flash')

def resize_image(image, max_size=500):
    """Resize image to reduce API usage while maintaining aspect ratio"""
    ratio = min(max_size/image.width, max_size/image.height)
    new_size = (int(image.width * ratio), int(image.height * ratio))
    return image.resize(new_size, Image.Resampling.LANCZOS)

def process_image(uploaded_file):
    """Process and prepare image for API"""
    if uploaded_file is None:
        return None
    
    try:
        # Open and resize image
        image = Image.open(uploaded_file)
        image = resize_image(image)
        
        # Convert to bytes
        buffer = io.BytesIO()
        image.save(buffer, format="JPEG", quality=80)
        image_bytes = buffer.getvalue()
        
        return [{"mime_type": "image/jpeg", "data": image_bytes}]
    except Exception as e:
        st.error(f"Error processing image: {str(e)}")
        return None

def analyze_image(image_parts, portion_size=""):
    """Analyze image using Gemini API"""
    if not image_parts:
        return None
        
    prompt = f"""
    Analyze this food image and provide:
    1. List of visible food items with estimated calories
    2. Total estimated calories
    3. Basic nutritional breakdown
    4. Health advice
    {f'Portion size: {portion_size}' if portion_size else ''}
    
    Keep the response concise and focus on what's clearly visible.
    """
    
    # Format the content properly for the API
    content_parts = [prompt, image_parts[0]]

    try:
        response = model.generate_content(content_parts)
        return response.text
    except Exception as e:
        error_message = str(e)

        if "429" in error_message:
            st.error("⚠️ API rate limit reached. Please wait 1–2 minutes and try again.")
        elif "404" in error_message or "model" in error_message.lower():
            st.error("⚠️ Model error from Gemini API. Double‑check that your key is a **Gemini** key (from ai.google.dev) and not another Google API key.")
        else:
            st.error(f"Gemini API error: {error_message}")

        return None

# Streamlit UI
st.set_page_config(page_title="Simple Calories Advisor")
st.title("📸 Food Calories Analyzer")

st.info("Upload a clear photo of your food to get calorie estimates and nutritional advice.")

# File upload
uploaded_file = st.file_uploader("Choose a food image...", type=["jpg", "jpeg", "png"])
portion_size = st.text_input("Portion size (optional, e.g., '1 cup' or '200g'):")

if uploaded_file:
    # Display uploaded image
    st.image(uploaded_file, caption="Uploaded Food Image", use_column_width=True)
    
    if st.button("Analyze Food"):
        with st.spinner("Analyzing your food..."):
            # Process image
            image_parts = process_image(uploaded_file)
            
            if image_parts:
                # Get analysis
                result = analyze_image(image_parts, portion_size)
                
                if result:
                    st.success("Analysis Complete!")
                    st.write(result)
                    
                    st.info("Note: Calorie estimates are approximate and may vary based on preparation methods and exact portions.")
