import requests
import pandas as pd

# 한국은행 ECOS API 키
API_KEY = "YZF0HD7MADG6CJPVUSMA"

# API 요청 URL
#url = f"http://ecos.bok.or.kr/api/StatisticSearch/{API_KEY}/json/kr/1/10000/508Y002/MM/201401/202312"
#url = f"http://ecos.bok.or.kr/api/StatisticSearch/{API_KEY}/json/kr/1/10000/101Y001/MM/201401/202312"
url = f"http://ecos.bok.or.kr/api/StatisticSearch/{API_KEY}/json/kr/1/10000/508Y002/MM/201401/202312/0000001"

# API 호출
response = requests.get(url)
data = response.json()
print(data)

# 데이터 처리
if "StatisticSearch" in data:
    results = data['StatisticSearch']['row']
    
    # 결과를 데이터프레임으로 변환
    df = pd.DataFrame(results)
    
    # 필요한 컬럼만 선택 (시간 및 M2 데이터)
    df = df[['TIME', 'DATA_VALUE']]
    
    # 컬럼명 변경
    df.columns = ['Date', 'M2']

    # 데이터 확인
    print(df)

    # 파일로 저장
    df.to_csv('m2_statistics.csv', index=False)
else:
    print("데이터를 불러오지 못했습니다.")

