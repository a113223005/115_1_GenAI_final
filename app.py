import base64
import json
import os
import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv

# 載入環境變數 (支援本機 .env 與 Streamlit Cloud Secrets)
load_dotenv()
api_key = os.getenv("OPENAI_API_KEY") or st.secrets.get("OPENAI_API_KEY", "")

st.set_page_config(page_title="智慧藥袋翻譯與用藥小幫手", page_icon="💊", layout="centered")

st.title("💊 智慧藥袋翻譯與用藥小幫手")
st.caption("上傳藥袋照片，自動辨識藥物名稱、白話用途、服用方式與常見副作用")

# 醫療安全免責聲明 (Demo 必備亮點)
st.warning("⚠️ **免責聲明**：本系統僅供資訊整理與衛教參考，不能取代醫師或藥師之專業診斷。若服藥後出現嚴重不適，請立即就醫。")

if not api_key:
    st.error("找不到 OPENAI_API_KEY，請檢查 .env 或 Streamlit Cloud Secrets 設定。")
    st.stop()

client = OpenAI(api_key=api_key)

# 定義結構化輸出 JSON Schema (延續期中專題核心技術)
MEDICATION_SCHEMA = {
    "type": "json_schema",
    "json_schema": {
        "name": "medication_bag_info",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "medications": {
                    "type": "array",
                    "description": "藥袋中辨識出的所有藥品清單",
                    "items": {
                        "type": "object",
                        "properties": {
                            "drug_name": {
                                "type": "string",
                                "description": "藥物商品名或學名（若無法辨識請填「未提及」）"
                            },
                            "purpose": {
                                "type": "string",
                                "description": "白話文說明此藥的主要用途與適應症"
                            },
                            "usage": {
                                "type": "string",
                                "description": "服用劑量與時間（例如：飯後服用、每日三次每次一顆）"
                            },
                            "side_effects": {
                                "type": "string",
                                "description": "藥袋上標示或該成分常見的副作用（如嗜睡、腸胃不適）"
                            },
                            "precautions": {
                                "type": "string",
                                "description": "飲食禁忌或特別注意事項（如避免開車、勿配葡萄柚）"
                            }
                        },
                        "required": ["drug_name", "purpose", "usage", "side_effects", "precautions"],
                        "additionalProperties": False
                    }
                }
            },
            "required": ["medications"],
            "additionalProperties": False
        }
    }
}

def encode_image(uploaded_file):
    return base64.b64encode(uploaded_file.getvalue()).decode("utf-8")

uploaded_file = st.file_uploader("📸 請上傳或拍攝藥袋照片 (JPG / PNG)", type=["jpg", "jpeg", "png"])

if uploaded_file is not None:
    st.image(uploaded_file, caption="已上傳的藥袋照片", use_container_width=True)
    
    if st.button("🔍 開始判讀藥袋資訊", type="primary", use_container_width=True):
        with st.spinner("AI 藥師正在仔細判讀藥袋文字與成分..."):
            try:
                base64_image = encode_image(uploaded_file)
                
                response = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "你是一位專業且親切的臨床藥師。請仔細閱讀使用者上傳的藥袋照片，"
                                "萃取出每一項藥物的名稱、用途、服用方式、副作用與注意事項。"
                                "請用長輩也看得懂的白話繁體中文說明。若藥袋上未印出副作用，請根據該藥物成分的醫學常識補充常見副作用；"
                                "若圖片模糊完全無法辨識某欄位，請填「無法辨識，請洽詢藥師」，切勿隨意猜測。"
                            )
                        },
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "請幫我判讀這張藥袋上的所有藥物資訊："},
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}
                                }
                            ]
                        }
                    ],
                    response_format=MEDICATION_SCHEMA,
                    temperature=0.2
                )
                
                result = json.loads(response.choices[0].message.content)
                meds = result.get("medications", [])
                
                if not meds:
                    st.info("未在圖片中偵測到明確的藥物資訊，請確認照片是否清晰。")
                else:
                    st.success(f"共辨識出 {len(meds)} 項藥物資訊！")
                    for idx, med in enumerate(meds, 1):
                        with st.container(border=True):
                            st.subheader(f"💊 藥物 {idx}：{med['drug_name']}")
                            st.markdown(f"**🎯 主要用途**：{med['purpose']}")
                            st.markdown(f"**⏰ 服用方式**：{med['usage']}")
                            st.markdown(f"**⚠️ 常見副作用**：{med['side_effects']}")
                            st.markdown(f"**🚫 注意事項**：{med['precautions']}")
                            
                    with st.expander("檢視原始 JSON 輸出"):
                        st.json(result)
                        
            except Exception as e:
                st.error(f"判讀過程中發生錯誤：{e}")