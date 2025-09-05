import streamlit as st
import csv
from datetime import datetime
from newspaper import Article
from openai import OpenAI
import requests
import pandas as pd
import os
from dotenv import load_dotenv
import io

# 환경변수 불러오기
load_dotenv()

# API 키 설정
GNEWS_API_KEY = os.getenv("GNEWS_API_KEY")
NEWSAPI_API_KEY = os.getenv("NEWSAPI_API_KEY")
SOLAR_API_KEY = os.getenv("SOLAR_API_KEY")
SOLAR_URL = os.getenv("SOLAR_URL")
POTENS_API_KEY = os.getenv("POTENS_API_KEY")
POTENS_URL = os.getenv("POTENS_URL")

# Streamlit 앱 제목 및 설명
st.title("코끼리공장 관심 뉴스 요약")
st.write("뉴스 API에서 뉴스를 수집하고 선택한 AI 모델로 요약합니다.")

# 사이드바에 설정 옵션
st.sidebar.title("설정")
api_option = st.sidebar.radio(
    "사용할 뉴스 API 선택",
    ["NewsAPI", "GNews"]
)

model_option = st.sidebar.radio(
    "요약에 사용할 AI 모델 선택",
    ["Solar-mini", "Potens AI"]
)

# 기본 검색어 설정
default_query = 'children OR kids OR toddlers OR childcare OR kindergarten OR recycling OR upcycling OR "circular economy" OR "plastic waste" OR "eco-friendly" OR "zero waste" OR "carbon neutrality"'

# 검색어 입력 (기본값 설정)
query = st.text_area("검색어", value=default_query, height=100)

# 날짜 입력
date_input = st.date_input("뉴스 수집 날짜", datetime.today())

# 뉴스 본문 가져오기 함수
def get_article_content(url):
    try:
        article = Article(url)
        article.download()
        article.parse()
        return article.text
    except Exception as e:
        st.error(f"기사 내용 가져오기 실패: {e}")
        return ""

# Solar-mini 모델로 요약 함수
def solar_summarize_article(content):
    prompt = f"""
다음 뉴스 기사를 3~5문장으로 요약해 주세요.
문장이 자연스럽게 끝나도록 하고, 기사 내용만 포함해 주세요.
코끼리공장이 관심 있는 주제는 참고용으로만 사용하며, 출력에 이 표현이나 회사명을 포함하지 마세요.

기사 내용:
{content}

코끼리공장이 관심 있는 주제 (참고용):
1. 아동 교육 및 발달
2. 부모 및 양육
3. 자원순환 및 환경
4. 장난감 및 교구
5. 정책 및 사업
"""
    try:
        # OpenAI 클라이언트 설정
        client = OpenAI(
            api_key=SOLAR_API_KEY,
            base_url=SOLAR_URL
        )
        
        # 스트리밍 없이 간단히 호출
        response = client.chat.completions.create(
            model="solar-mini",
            messages=[{"role": "user", "content": prompt}],
            stream=False,
            max_tokens=200  # 한글 기준 약 500자 내외
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        st.error(f"Solar-mini 요약 실패: {e}")
        return f"요약 실패: {e}"

# Potens AI로 요약 함수
def potens_summarize_article(content):
    prompt = f"""
다음 뉴스 기사를 3~5문장으로 요약해 주세요.
문장이 자연스럽게 끝나도록 하고, 기사 내용만 포함해 주세요.
코끼리공장이 관심 있는 주제는 참고용으로만 사용하며, 출력에 이 표현이나 회사명을 포함하지 마세요.

기사 내용:
{content}

코끼리공장이 관심 있는 주제 (참고용):
1. 아동 교육 및 발달
2. 부모 및 양육
3. 자원순환 및 환경
4. 장난감 및 교구
5. 정책 및 사업
"""
    try:
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {POTENS_API_KEY}"
        }
        data = {
            "prompt": prompt,
            "temperature": 0.7,
            "max_tokens": 500
        }
        response = requests.post(POTENS_URL, headers=headers, json=data)
        result = response.json()
        
        # Potens API 응답 구조에 따라 요약 추출
        if "message" in result:
            summary = result.get("message", "").strip()
        elif "choices" in result and len(result["choices"]) > 0:
            if "message" in result["choices"][0]:
                summary = result["choices"][0]["message"]["content"].strip()
            else:
                summary = result["choices"][0].get("text", "").strip()
        else:
            summary = "요약 실패: API 응답 형식 오류"
        
        return summary
    except Exception as e:
        st.error(f"Potens AI 요약 실패: {e}")
        return f"요약 실패: {e}"

# 뉴스 수집 및 요약 버튼
if st.button("뉴스 수집 및 요약 시작"):
    # API 키 확인
    if api_option == "NewsAPI" and not NEWSAPI_API_KEY:
        st.error("NewsAPI API 키가 설정되지 않았습니다. .env 파일을 확인해주세요.")
    elif api_option == "GNews" and not GNEWS_API_KEY:
        st.error("GNews API 키가 설정되지 않았습니다. .env 파일을 확인해주세요.")
    elif model_option == "Solar-mini" and (not SOLAR_API_KEY or not SOLAR_URL):
        st.error("Solar-mini API 설정이 완료되지 않았습니다. .env 파일을 확인해주세요.")
    elif model_option == "Potens AI" and (not POTENS_API_KEY or not POTENS_URL):
        st.error("Potens AI API 설정이 완료되지 않았습니다. .env 파일을 확인해주세요.")
    else:
        # 뉴스 수집 시작
        with st.spinner(f"{api_option}에서 뉴스를 수집 중입니다..."):
            formatted_date = date_input.strftime('%Y-%m-%d')
            
            if api_option == "NewsAPI":
                url = f"https://newsapi.org/v2/everything?q={query}&from={formatted_date}&sortBy=publishedAt&apiKey={NEWSAPI_API_KEY}"
                resp = requests.get(url).json()
                articles = resp.get("articles", [])
            else:  # GNews
                url = f"https://gnews.io/api/v4/search?q={query}&lang=ko&from={formatted_date}&sortby=publishedAt&token={GNEWS_API_KEY}"
                resp = requests.get(url).json()
                articles = resp.get("articles", [])
        
        if not articles:
            st.warning("검색 조건에 맞는 뉴스가 없습니다.")
        else:
            st.success(f"{len(articles)}건의 뉴스를 수집했습니다.")
            
            # 진행 상황 표시 준비
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            # 결과 저장용 리스트
            data_for_df = []
            
            # 각 기사 처리
            for i, article in enumerate(articles):
                status_text.text(f"{i+1}/{len(articles)} 처리 중: {article['title']}")
                
                # 기사 정보 추출
                url = article["url"]
                
                try:
                    # 기사 본문 가져오기
                    content = get_article_content(url)
                    
                    # 선택된 모델로 요약
                    if model_option == "Solar-mini":
                        summary = solar_summarize_article(content)
                    else:  # Potens AI
                        summary = potens_summarize_article(content)
                    
                    # 결과 저장
                    data_for_df.append({
                        "날짜": article.get("publishedAt"),
                        "출처": article.get("source", {}).get("name"),
                        "제목": article.get("title"),
                        "링크": url,
                        "설명": article.get("description"),
                        "요약": summary
                    })
                    
                    # GNews API는 country 정보를 제공하지만 NewsAPI는 제공하지 않음
                    if api_option == "GNews":
                        data_for_df[-1]["나라"] = article.get("source", {}).get("country")
                    
                except Exception as e:
                    st.error(f"기사 처리 중 오류 발생: {e}")
                    data_for_df.append({
                        "날짜": article.get("publishedAt"),
                        "출처": article.get("source", {}).get("name"),
                        "제목": article.get("title"),
                        "링크": url,
                        "설명": article.get("description"),
                        "요약": f"처리 실패: {str(e)}"
                    })
                    
                    # GNews API는 country 정보를 제공하지만 NewsAPI는 제공하지 않음
                    if api_option == "GNews":
                        data_for_df[-1]["나라"] = article.get("source", {}).get("country")
                
                # 진행 상황 업데이트
                progress_bar.progress((i + 1) / len(articles))
            
            # 진행 완료
            status_text.text("모든 기사 처리 완료!")
            
            # 결과를 데이터프레임으로 변환
            df = pd.DataFrame(data_for_df)
            
            # 결과 표시
            st.subheader("요약 결과")
            st.dataframe(df)
            
            # CSV 다운로드 버튼
            csv = df.to_csv(index=False, encoding="utf-8-sig")
            st.download_button(
                label="CSV 다운로드",
                data=csv,
                file_name=f"{api_option.lower()}_summary_{date_input.strftime('%Y%m%d')}_{model_option.replace('-', '_').lower()}.csv",
                mime="text/csv"
            )
            
            # 통계 정보 표시
            st.subheader("요약 통계")
            st.write(f"- 총 기사 수: {len(df)}")
            st.write(f"- 평균 요약 길이: {df['요약'].str.len().mean():.1f}자")
            st.write(f"- 최대 요약 길이: {df['요약'].str.len().max()}자")
            st.write(f"- 최소 요약 길이: {df['요약'].str.len().min()}자")

# 앱 정보 표시
st.sidebar.markdown("---")
st.sidebar.subheader("앱 정보")
st.sidebar.info(
    """
    **코끼리공장 뉴스 요약 도구**
    
    이 앱은 뉴스 API(NewsAPI 또는 GNews)를 통해 
    관련 뉴스를 수집하고, 선택한 AI 모델
    (Solar-mini 또는 Potens AI)을 사용하여 
    뉴스 기사를 요약합니다.
    """
)
