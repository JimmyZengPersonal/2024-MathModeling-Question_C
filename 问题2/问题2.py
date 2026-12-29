import pandas as pd
import numpy as np
from pulp import LpMaximize, LpProblem, LpVariable, lpSum, LpStatus, value

# 读取数据
attachment1 = pd.read_excel('../赛题/附件1.xlsx',sheet_name=0)  # 地块信息
attachment2 = pd.read_excel('../赛题/附件1.xlsx',sheet_name=1)  # 地块信息
forecast_data = pd.read_excel('2024_2030农作物预测结果.xlsx')  # 预测数据

# 处理 NaN 值
attachment1 = attachment1.fillna(0)
attachment2 = attachment2.fillna(0)
forecast_data = forecast_data.fillna(0)

# 查看数据框列名，确保列名与代码一致
print(attachment1.columns)
print(attachment2.columns)
print(forecast_data.columns)

# 使用实际列名创建 plots 和 crops
plots = attachment1[['地块名称', '地块类型', '地块面积/亩']].to_dict('records')
crops = forecast_data[['地块类型', '作物编号', '作物名称', '年份', '预计销售量', '预计亩产量', '预计种植成本', '预计销售价格']].to_dict('records')
plots2 = attachment2[['作物编号',	'作物名称', '作物类型', '种植耕地']].to_dict('records')

# 定义优化模型
model = LpProblem(name="Crop-Optimization", sense=LpMaximize)

# 定义变量
years = range(2024, 2031)
seasons = [1, 2]
x = LpVariable.dicts("x", ((i['地块名称'], j['作物名称'], t, s) for i in plots for j in crops for t in years for s in seasons), lowBound=0, cat="Continuous")
z = LpVariable.dicts("z", ((i['地块名称'], j['作物名称'], t, s) for i in plots for j in crops for t in years for s in seasons), lowBound=0, cat="Continuous")
y = LpVariable.dicts("y", ((i['地块名称'], j['作物名称'], t, s) for i in plots for j in crops for t in years for s in seasons), lowBound=0, upBound=1, cat="Binary")

# 目标函数
model += lpSum(
    (z[i['地块名称'], j['作物名称'], t, s] * j['预计销售价格'] +
     (x[i['地块名称'], j['作物名称'], t, s] - z[i['地块名称'], j['作物名称'], t, s]) * 0.5 * j['预计销售价格']
    ) - x[i['地块名称'], j['作物名称'], t, s] * j['预计种植成本']
    for i in plots for j in crops for t in years for s in seasons
)

# 约束条件
# 1. 每个地块每年的总种植面积（包括两季）不能超过其实际面积
for i in plots:
    for j in crops:
        for t in years:
            for s in seasons:
                model += x[i['地块名称'], j['作物名称'], t, s] <= i['地块面积/亩']

# 2. 作物实际销售产量不能超过作物的总产量和预期销售量
for i in plots:
    for j in crops:
        for t in years:
            for s in seasons:
                model += z[i['地块名称'], j['作物名称'], t, s] <= x[i['地块名称'], j['作物名称'], t, s] * j['预计亩产量']
                model += z[i['地块名称'], j['作物名称'], t, s] <= i['地块面积/亩'] * j['预计亩产量']

# 3. 不重茬约束: 同一地块不能在连续的两年同一季种植相同作物
for i in plots:
    for j in crops:
        for t in range(2025, 2031):
            for s in seasons:
                model += y[i['地块名称'], j['作物名称'], t, 1] + y[i['地块名称'], j['作物名称'], t-1, 2] <= 1
                model += y[i['地块名称'], j['作物名称'], t, 1] + y[i['地块名称'], j['作物名称'], t, 2] <= 1

# 4. 每三年内必须种植一次豆类作物（考虑季次）
for i in plots:
    for t in range(2024, 2028):
        for s in seasons:
            model += lpSum(y[i['地块名称'], j['作物名称'], t+k, s] for j in plots2 if j['作物类型'] == ['粮食（豆类）', '蔬菜（豆类）'] for k in range(3)) >= 1

# 5. 面积约束: 如果某地块某季种植某作物，则种植面积必须大于0
for i in plots:
    for j in crops:
        for t in years:
            for s in seasons:
                model += x[i['地块名称'], j['作物名称'], t, s] <= y[i['地块名称'], j['作物名称'], t, s] * i['地块面积/亩']

# 约束条件 6：平旱地、梯田和山坡每年只能种植一季度粮食类作物
for t in years:
    for i in plots:
        if i['地块类型'] in ['平旱地', '梯田', '山坡地']:
            for j in plots2:
                if j['作物类型'] ==[ '粮食','粮食（豆类）']:
                    model += lpSum(y[i['地块名称'], j['作物名称'], t, s] for s in seasons) <= 1

# 约束条件 7：水浇地适宜每年种植一季水稻或蔬菜
for j in crops:
    if j['作物名称'] in ['豇豆', '刀豆', '芸豆', '土豆', '西红柿', '茄子', '菠菜', '青椒', '菜花', '包菜', '油麦菜',
                         '小青菜', '黄瓜', '生菜', '辣椒', '空心菜', '黄心菜', '芹菜']:
        for t in years:
            for i in plots:
                if i['地块类型'] == '水浇地':
                    model += lpSum(y[i['地块名称'], j['作物名称'], t, 1]) <= 1  # 只能种植一季水稻

for t in years:
    for i in plots:
        if i['地块类型'] == '水浇地':
            for j in crops:
                if j['作物名称'] not in ['大白菜', '白萝卜', '红萝卜', '水稻']:
                    model += lpSum(y[i['地块名称'], j['作物名称'], t, 2] for s in seasons) == 0  # 最多种植一季蔬菜类作物

# 约束条件 8：普通大棚每年种植一季蔬菜和一季食用菌
for j in crops:
    if j['作物名称'] in ['豇豆', '刀豆', '芸豆', '土豆', '西红柿', '茄子', '菠菜', '青椒', '菜花', '包菜', '油麦菜',
                         '小青菜', '黄瓜', '生菜', '辣椒', '空心菜', '黄心菜', '芹菜']:
        for t in years:
            for i in plots:
                if i['地块类型'] == '普通大棚':
                    model += lpSum(y[i['地块名称'], j['作物名称'], t, 1]) <= 1  # 一年只能种植一季蔬菜

for j2 in crops:
    if j2['作物名称'] in ['榆黄菇', '香菇', '白灵菇', '羊肚菌']:
        for t in years:
            for i in plots:
                if i['地块类型'] == '普通大棚':
                    model += lpSum(y[i['地块名称'], j2['作物名称'], t, 2]) <= 1  # 一年只能种植一季食用菌

# 约束条件 9：智慧大棚每年两季蔬菜
for j in crops:
    if j['作物名称'] not in ['豇豆', '刀豆', '芸豆', '土豆', '西红柿', '茄子', '菠菜', '青椒', '菜花', '包菜',
                         '油麦菜', '小青菜', '黄瓜', '生菜', '辣椒', '空心菜', '黄心菜', '芹菜']:
        for t in years:
            for i in plots:
                if i['地块类型'] == '智慧大棚':
                    model += lpSum(y[i['地块名称'], j['作物名称'], t, 1]) + lpSum(y[i['地块名称'], j['作物名称'], t, 2]) <= 2

# 求解模型
model.solve()

# 输出结果
status = LpStatus[model.status]
print(f"状态: {status}")
for i in plots:
        for j in crops:
            for t in years:
                for s in seasons:
                    if x[i['地块名称'], j['作物名称'], t, s].value() > 0:
                        print(f"地块 {i['地块名称']} 在第 {t} 年第 {s} 季种植 {j['作物名称']} {x[i['地块名称'], j['作物名称'], t, s].value()} 亩")

# # 将结果保存到DataFrame
# results = []
# for v in model.variables():
#     if v.varValue > 0:
#         data = v.name.split('_')
#         plot = data[1]
#         crop = data[2]
#         year = int(data[3])
#         season = int(data[4])
#         results.append([plot, crop, year, season, v.varValue])
#
# results_df = pd.DataFrame(results, columns=['地块名称', '作物名称', '年份', '季次', '种植面积'])
# results_df.to_excel('最优种植方案.xlsx', index=False)
#
# print("最优种植方案已保存。")
