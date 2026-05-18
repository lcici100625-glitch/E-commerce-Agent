import requests

class GaodeAPI:
    def __init__(self, api_key):
        self.api_key = api_key

    def geocode(self, address):
        # 地理编码：地址转经纬度
        url = "https://restapi.amap.com/v3/geocode/geo"
        params = {
            "key": self.api_key,
            "address": address,
            # "city": "全国"
            "city": "深圳"
        }
        response = requests.get(url, params=params).json()
        if response["status"] == "1" and response["count"] != "0":
            return response["geocodes"][0]["location"]  # 返回经纬度字符串（如"116.480881,39.989410"）
        return None

    def search_flower_shops(self, location):
        # 周边搜索：按距离排序
        url = "https://restapi.amap.com/v3/place/around"
        params = {
            "key": self.api_key,
            "location": location,
            "types": "060501",  # 花店类别编码
            "radius": 5000,     # 搜索半径（米）
            "sortrule": "distance",  # 按距离升序
            "offset": 20,        # 返回结果数量
            "extensions": "all"  # 关键参数：获取完整信息（含电话）
        }
        response = requests.get(url, params=params).json()
        return response.get("pois", [])


api = GaodeAPI("65329e7682cc8a3760042cdff65cef85")
address = "深圳市罗湖区莲塘街道鹏基工业区711栋"
location = api.geocode(address)
if location:
    shops = api.search_flower_shops(location)
    for shop in shops:
        print(f"名称：{shop['name']}，电话：{shop.get('tel', '无')}，距离：{shop['distance']}米，地址：{shop['address']}")