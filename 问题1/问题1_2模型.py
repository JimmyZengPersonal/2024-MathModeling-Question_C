from pulp import LpMaximize, LpProblem, LpVariable, lpSum, LpStatus, value
import pandas as pd

# 读取数据
attachment1 = pd.read_excel('附件1.xlsx')  # 地块信息
attachment2 = pd.read_excel('../数据预处理/合并附件1_2.xlsx')  # 2023年作物种植数据

# 处理 NaN 值
attachment1 = attachment1.fillna(0)
attachment2 = attachment2.fillna(0)

# 查看数据框列名，确保列名与代码一致
print(attachment1.columns)
print(attachment2.columns)

# 使用实际列名创建 plots 和 crops
plots = attachment1[['地块名称', '地块类型', '地块面积/亩']].to_dict('records')
crops = attachment2[['作物名称', '作物类型', '每亩利润（元）','平均销售单价/(元/斤)','种植成本/(元/亩)','亩产量/斤']].to_dict('records')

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
    (z[i['地块名称'], j['作物名称'], t, s] * j['平均销售单价/(元/斤)'] +
     (x[i['地块名称'], j['作物名称'], t, s] - z[i['地块名称'], j['作物名称'], t, s]) * 0.5 * j['平均销售单价/(元/斤)']
    ) - x[i['地块名称'], j['作物名称'], t, s] * j['种植成本/(元/亩)']
    for i in plots for j in crops for t in years for s in seasons
)

# 约束条件
# 1. 每个地块每年的总种植面积（包括两季）不能超过其实际面积

for i in plots:
    for j in crops:
        for t in years:
            for s in seasons:
                model += x[i['地块名称'], j['作物名称'], t, s] <= i['地块面积/亩']
#
# for i in plots:
#     for t in years:
#         model += lpSum(x[i['地块名称'], j['作物名称'], t, s] for j in crops for s in seasons) <= i['地块面积/亩']

# 2. 作物实际销售产量不能超过作物的总产量和预期销售量
for i in plots:
    for j in crops:
        for t in years:
            for s in seasons:
                model += z[i['地块名称'], j['作物名称'], t, s] <= x[i['地块名称'], j['作物名称'], t, s] * j['亩产量/斤']
                model += z[i['地块名称'], j['作物名称'], t, s] <= i['地块面积/亩']* j['亩产量/斤']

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
            model += lpSum(y[i['地块名称'], j['作物名称'], t+k, s] for j in crops if j['作物类型'] == '粮食（豆类）' for k in range(3)) >= 1

# 5. 面积约束: 如果某地块某季种植某作物，则种植面积必须大于0
for i in plots:
    for j in crops:
        for t in years:
            for s in seasons:
                model += x[i['地块名称'], j['作物名称'], t, s] <= y[i['地块名称'], j['作物名称'], t, s] * i['地块面积/亩']

#约束条件 6：平旱地、梯田和山坡每年只能种植一季度粮食类作物:
for t in years:
    for i in plots:
        # 检查是否是 '平旱地'、'梯田'、'山坡地'
        if i['地块类型'] in ['平旱地', '梯田', '山坡地']:
            # 限制种植粮食类作物
            for j in crops:
                if j['作物类型'] == '粮食类':
                    model += lpSum(y[i['地块名称'], j['作物名称'], t, s]for s in seasons) <= 1

#约束条件 7：水浇地适宜每年种植一季水稻或蔬菜
# 水稻每年只能种植一季
for j in crops:
    if j['作物名称'] in ['豇豆', '刀豆', '芸豆', '土豆', '西红柿', '茄子', '菠菜', '青椒', '菜花', '包菜', '油麦菜',
                         '小青菜', '黄瓜', '生菜', '辣椒', '空心菜', '黄心菜', '芹菜']:
        for t in years:
            for i in plots :
                if i['地块类型'] == '水浇地':
                    model += lpSum(y[i['地块名称'], j['作物名称'], t, 1]
                           ) <= 1  # 只能种植一季水稻

# 蔬菜类作物（大白菜、白萝卜、红萝卜）每年最多种植一季
for t in years:
    for i in plots:
        if i['地块类型'] == '水浇地':
                   for j in crops :
                       if j['作物名称']  not in ['大白菜', '白萝卜', '红萝卜','水稻']:
                            model += lpSum(y[i['地块名称'], j['作物名称'], t, 2]
                            for s in seasons) == 0  # 最多种植一季蔬菜类作物
for t in years:
    for i in plots:
        if i['地块类型'] == '水浇地':
                   for j in crops :
                       if j['作物名称'] in ['水稻']:
                            model += lpSum(y[i['地块名称'], j['作物名称'], t, s]
                            for s in seasons) <= 1
# 约束条件 8：普通大棚每年种植一季蔬菜和一季食用菌

# 约束：普通大棚每年种植一季蔬菜
for j in crops:
    if j['作物名称'] in ['豇豆', '刀豆', '芸豆', '土豆', '西红柿', '茄子', '菠菜', '青椒', '菜花', '包菜', '油麦菜',
                         '小青菜', '黄瓜', '生菜', '辣椒', '空心菜', '黄心菜', '芹菜']:
        for t in years:
            for i in plots:
                if i['地块类型'] == '普通大棚':
                    model += lpSum(y[i['地块名称'], j['作物名称'], t, 1]
                           ) <= 1  # 一年只能种植一季蔬菜
for j in crops:
    if j['作物名称']not in ['豇豆', '刀豆', '芸豆', '土豆', '西红柿', '茄子', '菠菜', '青椒', '菜花', '包菜', '油麦菜',
                         '小青菜', '黄瓜', '生菜', '辣椒', '空心菜', '黄心菜', '芹菜']:
        for t in years:
            for i in plots:
                if i['地块类型'] == '普通大棚':
                    model += lpSum(y[i['地块名称'], j['作物名称'], t, 2]
                           ) == 0
# 约束：普通大棚每年种植一季食用菌
for j2 in crops:
    if j2['作物名称'] in ['榆黄菇', '香菇', '白灵菇', '羊肚菌']:
        for t in years:
            for i in plots:
                if i['地块类型'] == '普通大棚':
                    model += lpSum(y[i['地块名称'], j2['作物名称'], t, 2]
                         ) <= 1  # 一年只能种植一季食用菌1
for j2 in crops:
    if j2['作物名称'] in ['榆黄菇', '香菇', '白灵菇', '羊肚菌']:
        for t in years:
            for i in plots:
                if i['地块类型'] == '普通大棚':
                    model += lpSum(y[i['地块名称'], j2['作物名称'], t, 1]
                         ) ==0
# 约束条件 8：智慧大棚每年两季蔬菜
for j in crops:
    if j['作物名称'] not in ['豇豆', '刀豆', '芸豆', '土豆', '西红柿', '茄子', '菠菜', '青椒', '菜花', '包菜',
                         '油麦菜', '小青菜', '黄瓜', '生菜', '辣椒', '空心菜', '黄心菜', '芹菜']:
        for t in years:
            for i in plots :
                if i['地块类型'] == '智慧大棚':
                    model += lpSum(y[i['地块名称'], j['作物名称'], t, 1]+y[i['地块名称'], j['作物名称'], t, 2]
                              )== 0  # 每个季次种植一种蔬菜
for j in crops:
    if j['作物名称'] in ['大白菜','白萝卜','红萝卜']:
        for t in years:
            for i in plots :
                if i['地块类型'] == '智慧大棚':
                    model += lpSum(y[i['地块名称'], j['作物名称'], t, 1]+y[i['地块名称'], j['作物名称'], t, 2]
                              ) ==0  # 每个季次种植一种蔬菜

# 约束条件 9：种植面积不宜过小，地块阈值为6亩，大棚阈值为0.3亩

# 地块阈值: 平旱地、梯田、山坡地和水浇地的种植面积不小于 6 亩
for i in plots:
    if i['地块类型'] in ['平旱地', '梯田', '山坡地', '水浇地']:
        for t in years:
            for s in seasons:
                model += lpSum(x[i['地块名称'], j['作物名称'], t, s] for j in crops) >= 6

# 大棚阈值: 普通大棚和智慧大棚的种植面积不小于 0.3 亩
for i in plots:
    if i['地块类型'] in ['普通大棚', '智慧大棚']:
        for t in years:
            for s in seasons:
                model += lpSum(x[i['地块名称'], j['作物名称'], t, s] for j in crops) >= 0.3

# 如果种植面积 x 为 0，则 y 必须为 0（即不种植作物）
for i in plots:
    for j in crops:
        for t in years:
            for s in seasons:
                # 如果种植面积为0，那么对应的 y 必须为 0
                model += x[i['地块名称'], j['作物名称'], t, s] <= y[i['地块名称'], j['作物名称'], t, s] * i['地块面积/亩']

# 求解模型
status = model.solve()

# 输出结果
print(f"求解状态: {LpStatus[status]}")
# if status == 1:
for i in plots:
        for j in crops:
            for t in years:
                for s in seasons:
                    if x[i['地块名称'], j['作物名称'], t, s].value() > 0:
                        print(f"地块 {i['地块名称']} 在第 {t} 年第 {s} 季种植 {j['作物名称']} {x[i['地块名称'], j['作物名称'], t, s].value()} 亩")
# else:
#     print("未找到可行解。")

# 输出最大化的目标函数值
print(f"Total Profit: {value(model.objective)}")

# # # 提取结果并写入 Excel
# crop_names = [j['作物名称'] for j in crops]
# plots_names = [i['地块名称'] for i in plots]
# results = {}
#
# for t in years:
#     for s in seasons:
#         # 创建 DataFrame
#         df = pd.DataFrame(index=plots_names, columns=['季节'] + crop_names)
#         df['季节'] = '第一季' if s == 1 else '第二季'
#
#         for i in plots:
#             for j in crops:
#                 area = x[i['地块名称'], j['作物名称'], t, s].value()
#                 if area is not None and area > 0:
#                     df.loc[i['地块名称'], j['作物名称']] = area
#                 else:
#                     df.loc[i['地块名称'], j['作物名称']] = 0
#
#         # 添加到结果字典中
#         results[f'{t}-Q{s}'] = df
#
# # 将结果写入 Excel
# with pd.ExcelWriter('种植面积预测.xlsx') as writer:
#     for sheet_name, df in results.items():
#         df.to_excel(writer, sheet_name=sheet_name)
#
# print(f"优化结果已保存到 '种植面积预测.xlsx'")