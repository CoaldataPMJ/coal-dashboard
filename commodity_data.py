"""只读提取天气预测与氨醇；原表零观测置空，不改写工作簿。"""
from datetime import date, time
import math
import re
from thermal_data import shift_month


def extract_weather(sheet):
    rows = sheet.rows
    if rows[2][0] == "口径":
        regions = []
        for name, col, offset in (("欧洲（EU+UK）", 1, 1), ("东北亚", 2, 5)):
            models = []
            for row in rows[11:16]:
                values = [float(str(v).replace("−", "-")) for v in row[offset:offset+4]]
                models.append(dict(zip(("value", "vsNormal", "vsTenYear", "revision"), values), name=row[0]))
            history = [{"year": label, "value": rows[i][col], "forecast": i == 3}
                       for label, i in (("同期常态", 4), ("十年均值", 6), ("本期预测", 3))]
            regions.append(dict(name=name, history=history, models=models, normal=rows[4][col],
                                tenYear=rows[6][col], rank=rows[8][col]))
        return dict(period=str(rows[3][0]).split("，")[0] + " · 14天", unit="度日（°C·日）",
                    revisionLabel=rows[22][0], summaryOnly=True, regions=regions)
    regions = []
    for name, col, model_col in (("欧洲（EU+UK）", 1, 1), ("东北亚", 2, 5)):
        history = [{"year": int(r[0]), "value": r[col], "forecast": False}
                   for r in rows[7:17] if isinstance(r[0], (int, float))]
        forecast_year = int(re.search(r"\d{4}", str(rows[17][0])).group())
        history.append({"year": forecast_year, "value": rows[17][col], "forecast": True})
        models = [{"name": r[0], "value": r[model_col], "vsNormal": r[model_col+1],
                   "vsTenYear": r[model_col+2], "revision": r[model_col+3]} for r in rows[26:31]]
        regions.append({"name": name, "history": history, "models": models,
                        "normal": rows[18][col], "tenYear": rows[19][col],
                        "rank": rows[36][col], "revision": rows[39][col]})
    period_match = re.search(r"(\d+月\d+日)至(\d+日).*?(\d+)天", str(rows[0][0]))
    period = f"{period_match[1]}—{period_match[2]}（{period_match[3]}天）" if period_match else str(rows[4][0])
    return {"period": period, "unit": "度日（°C·日）", "regions": regions,
            "source": "Raw data-天气预测", "sourceUrl": "https://gasalpha.com/global-dd"}


def extract_commodity(sheet, epoch, parse_date):
    dates, indices, series, groups = [], {}, {}, []
    def index(day):
        stamp = day.isoformat()
        if stamp not in indices:
            indices[stamp] = len(dates); dates.append(stamp)
        return indices[stamp]
    def number(v, excel_time=False):
        if isinstance(v, time) and excel_time:
            v = (v.hour*3600+v.minute*60+v.second)/86400
        return round(v, 8) if isinstance(v, (int,float)) and not isinstance(v,bool) and math.isfinite(v) and v != 0 else None
    def add_group(gid, title, panels):
        result = []
        for pid, label, unit, datecol, columns, names, start, frequency in panels:
            ids = []
            for col, name in zip(columns, names):
                sid = f"{gid}-{col}"; values = {}
                for row in sheet.rows[start-1:]:
                    raw = row[datecol-1]
                    if frequency == 'quarterly':
                        match = re.fullmatch(r'([1-4])Q(\d{4})', str(raw))
                        day = date(int(match[2]), (int(match[1])-1)*3+1, 1) if match else None
                    else: day = parse_date(raw, epoch)
                    if not day or not 2021 <= day.year <= 2026: continue
                    value = number(row[col-1], excel_time=(col==27))
                    if value is not None or day not in values: values[day] = value
                points = []
                for day, value in sorted(values.items()):
                    changes=[]
                    for months in (3 if frequency=='quarterly' else 1,12):
                        target=shift_month(day,-months); base=values.get(target)
                        changes.append([round(value/base-1,8),index(target)] if value is not None and base is not None and base>0 else [None,None,'missing'])
                    points.append([index(day),value,*changes])
                valid=[d.isoformat() for d,v in sorted(values.items()) if v is not None]
                series[sid]={"id":sid,"name":name,"unit":unit,"frequency":frequency,
                             "cadence":"market" if frequency=='daily' else 'sparse',"points":points,
                             "changeUnit":"%","firstValidDate":valid[0] if valid else None,
                             "latestValidDate":valid[-1] if valid else None,
                             "source":{"sheet":sheet.name,"dateColumn":datecol,"valueColumns":[col]}}
                ids.append(sid)
            result.append({"id":pid,"name":label,"note":"","seriesIds":ids})
        groups.append({"id":gid,"name":title,"panels":result})
    add_group('contract','甲醇合同价',[
        ('usd','甲醇合同价 · 美元/吨','美元/吨',1,[3,5,6],['北美（MNDRP）','亚洲（APCP）','中国（CPCP）'],8,'monthly'),
        ('eur','欧洲甲醇合同价','欧元/吨',1,[4],['欧洲（MEPCP）'],8,'monthly'),
        ('gal','北美甲醇合同价 · 美元/加仑','美元/加仑',1,[2],['北美（MNDRP）'],8,'monthly')])
    add_group('industry','行业指数',[
        ('indices','合成氨与甲醇行业指数','点',9,[10,11],['合成氨行业指数','甲醇行业指数'],5,'daily')])
    add_group('green','绿氨季度价格',[
        ('regions','绿氨分地区价格','美元/吨',16,list(range(17,23)),['美国','加拿大','澳大利亚','印度','德国','西北欧'],3,'quarterly')])
    add_group('methanol','甲醇分地区价格',[
        ('regions','甲醇分地区价格','美元/千克',26,list(range(27,34)),['东北亚','北美','南美','欧洲','东南亚','中东','非洲'],4,'monthly')])
    add_group('ammonia','合成氨分地区价格',[
        ('regions','合成氨分地区价格','美元/千克',35,list(range(36,42)),['东北亚','北美','南美','欧洲','中东','非洲'],4,'monthly')])
    return {"groups":groups,"dates":dates,"series":series}
