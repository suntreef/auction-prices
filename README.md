# auction-prices 拍卖成交行情数据

古钱币拍卖成交价公开数据，供钱币博物馆（suntreef/qianbi-museum）一键导入作估值参考锚点。

## 结构
- `index.json`：场次索引，博物馆默认数据源指向它
- `<拍卖行拼音>/<日期>-<场次>.json`：每场一个文件

## 场次文件格式
```json
{
  "auction": "中贸圣佳2026秋拍·历代古钱（一）",
  "house": "中贸圣佳",
  "session": "2026秋拍·历代古钱（一）",
  "sale_date": "2026-12-15",
  "source_url": "来源原文链接",
  "records": [
    {"lot_name": "品名", "price": 944000, "price_type": "含佣成交"}
  ]
}
```
price_type：含佣成交 / 落槌。价格必须是来源原文，绝不推算补全；来源没写的不要加。

## 加新拍卖会
1. 按格式新增场次 JSON
2. 在 index.json 的 auctions 里加一条
3. 用户端钱币博物馆「拍卖成交行情 → 检查更新」即导入新场次（自动去重）
