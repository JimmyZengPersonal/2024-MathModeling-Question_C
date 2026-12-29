import pulp
import pandas as pd
import numpy as np
from scipy.optimize import linprog
import random
import warnings

warnings.filterwarnings('ignore')
# Step 1: 加载数据
file_1_path = 'data/2023年的种植数据与销售量.xlsx'
file_2_path = 'output/各作物聚合后销售量与价格.xlsx'
file_3_path = 'data/各作物适合种植的地块类型与季别.xlsx'
file_4_path = 'data/乡村的现有耕地.xlsx'

df1 = pd.read_excel(file_1_path)
df2 = pd.read_excel(file_2_path)
df3 = pd.read_excel(file_3_path)
df4 = pd.read_excel(file_4_path)

# 提取地块和作物信息
land_types = df4['地块名称'].unique().tolist()


# 根据df3筛选适合第一季和第二季的作物
def get_suitable_crops(season):
    if season == '第一季':
        suitable_crops = df3[df3[f'水浇地第一季'] == 1]['作物名称'].tolist() + \
                         df3[df3[f'普通大棚第一季'] == 1]['作物名称'].tolist() + \
                         df3[df3[f'智慧大棚第一季'] == 1]['作物名称'].tolist() + \
                         df3[df3[f'平旱地'] == 1]['作物名称'].tolist() + \
                         df3[df3[f'梯田'] == 1]['作物名称'].tolist() + \
                         df3[df3[f'山坡地'] == 1]['作物名称'].tolist()
    else:
        suitable_crops = df3[df3[f'水浇地第二季'] == 1]['作物名称'].tolist() + \
                         df3[df3[f'普通大棚第二季'] == 1]['作物名称'].tolist() + \
                         df3[df3[f'智慧大棚第二季'] == 1]['作物名称'].tolist()
    return suitable_crops


suitable_crops_first_season = get_suitable_crops('第一季')
suitable_crops_second_season = get_suitable_crops('第二季')

# 过滤不在suitable_crops中的作物
crops_first_season = [crop for crop in df1['作物名称_x'].unique() if crop in suitable_crops_first_season]
crops_second_season = [crop for crop in df1['作物名称_x'].unique() if crop in suitable_crops_second_season]

# 能在第二季的地块
land_types_second_season = ['D1', 'D2', 'D3', 'D4', 'D5', 'D6', 'D7', 'D8',
                            'E1', 'E2', 'E3', 'E4', 'E5', 'E6', 'E7', 'E8', 'E9', 'E10', 'E11', 'E12', 'E13', 'E14',
                            'E15', 'E16',
                            'F1', 'F2', 'F3', 'F4']

# 为了减少计算量，可以随机选择作物的数量
num_crops_to_select = 9


# 创建了地块与作物的一一映射，确保符合地块类型的规定，并随机选择
def create_land_crop_mapping(land_types, crops, season):
    land_crop_mapping = {}
    for land in land_types:
        land_type = df4[df4['地块名称'] == land]['地块类型'].values[0]
#第一季种植的地块
        if season == '第一季':
            if land_type == '平旱地':
                suitable_for_land = df3[df3['平旱地'] == 1]['作物名称'].tolist()
            elif land_type == '梯田':
                suitable_for_land = df3[df3['梯田'] == 1]['作物名称'].tolist()
            elif land_type == '山坡地':
                suitable_for_land = df3[df3['山坡地'] == 1]['作物名称'].tolist()
            elif land_type == '水浇地':
                suitable_for_land = df3[df3['水浇地第一季'] == 1]['作物名称'].tolist()
            elif land_type == '普通大棚':
                suitable_for_land = df3[df3['普通大棚第一季'] == 1]['作物名称'].tolist()
            elif land_type == '智慧大棚':
                suitable_for_land = df3[df3['智慧大棚第一季'] == 1]['作物名称'].tolist()
        # 第二季种植的地块
        else:
            if land_type == '水浇地':
                suitable_for_land = df3[df3['水浇地第二季'] == 1]['作物名称'].tolist()
            elif land_type == '普通大棚':
                suitable_for_land = df3[df3['普通大棚第二季'] == 1]['作物名称'].tolist()
            elif land_type == '智慧大棚':
                suitable_for_land = df3[df3['智慧大棚第二季'] == 1]['作物名称'].tolist()

        available_crops = [crop for crop in crops if crop in suitable_for_land]
#判断条件
        if len(available_crops) > num_crops_to_select:
            selected_crops = random.sample(available_crops, num_crops_to_select)
        else:
            selected_crops = available_crops

        land_crop_mapping[land] = selected_crops

    return land_crop_mapping


# 定义随机生成函数，根据题目的波动范围计算
def random_range(value, percent):
    return value * (1 + np.random.uniform(-percent, percent))


# 引入风险评估
def assess_risk(crop, year, crop_type):
    # 风险评分：0-1之间，越高风险越大
    base_risk = random.uniform(0.1, 0.3)

    # 考虑年份影响
    year_factor = (year - 2023) * 0.01

    # 考虑作物类型
    if crop_type == '粮食':
        type_factor = -0.05  # 粮食作物降低0.5风险
    elif crop_type == '蔬菜':
        type_factor = 0.05  # 蔬菜作物增加0.05风险
    else:
        type_factor = 0.1  # 其他作物风险增加0.1

    return min(max(base_risk + year_factor + type_factor, 0), 1)


# 相关性矩阵
correlation_matrix = {
    '粮食': {'cost_price': -0.201, 'cost_quantity': 0.231, 'price_quantity': -0.509},
    '豆类': {'cost_price': -0.38, 'cost_quantity': 0.37, 'price_quantity': -0.17},
    '蔬菜': {'cost_price': 0.282, 'cost_quantity': -0.224, 'price_quantity': -0.408},
    '食用菌': {'cost_price': 0.505, 'cost_quantity': -0.109, 'price_quantity': -0.823}
}


# 生成销售量、亩产量、种植成本和销售价格的随机值, 改进：生成参数时考虑风险
def generate_random_parameters(crop, year, crop_type):
    yield_data = df1[(df1['作物名称_x'] == crop)]['亩产量/斤'].values[0]
    price_data = df2[df2['作物名称'] == crop]['销售单价/(元/斤)'].values[0]
    cost_data = df1[(df1['作物名称_x'] == crop)]['种植成本/(元/亩)'].values[0]
    sales_volume_2023 = df2[df2['作物名称'] == crop]['销售量/斤'].values[0]

    if crop in correlation_matrix:
        correlation = correlation_matrix[crop]
    else:
        correlation = {'cost_price': 0, 'cost_quantity': 0, 'price_quantity': 0}

    # 销售量调整
    sales_volume_growth = np.random.uniform(0.95, 1.05) if crop not in ['小麦', '玉米'] else np.random.uniform(1.05,
                                                                                                               1.10)
    sales_volume = sales_volume_2023 * (1 + sales_volume_growth)

    # 亩产量调整
    yield_variation = np.random.uniform(0.9, 1.1)
    yield_per_acre = yield_data * yield_variation

    # 种植成本调整
    cost_increase = np.random.uniform(0.05, 0.1)
    cost_per_acre = cost_data * (1 + cost_increase)

    # 销售价格调整
    if crop in ['食用菌', '羊肚菌']:
        price_decrease = np.random.uniform(0.01, 0.05) if crop == '食用菌' else 0.05
        price_per_unit = price_data * (1 - price_decrease)
    else:
        price_increase = np.random.uniform(0.05, 0.1)
        price_per_unit = price_data * (1 + price_increase)

    # 风险调整
    if crop_type == '粮食':
        sales_volume = sales_volume_2023 * (1 + np.random.uniform(0.05, 0.1)) ** (year - 2023)
    else:
        sales_volume = sales_volume_2023 * (1 + np.random.uniform(-0.05, 0.05)) ** (year - 2023)

    yield_per_acre = random_range(yield_data, 0.1)
    cost_per_acre = cost_data * (1 + 0.05) ** (year - 2023)

    if crop_type == '粮食':
        price_per_unit = price_data
    elif crop_type == '蔬菜':
        price_per_unit = price_data * (1 + 0.05) ** (year - 2023)
    else:
        price_decrease = 0.01 * np.random.uniform(1, 5) if crop != '羊肚菌' else 0.05
        price_per_unit = price_data * (1 - price_decrease) ** (year - 2023)

    risk_score = assess_risk(crop, year, crop_type)

    # 根据风险调整参数
    yield_per_acre *= (1 - risk_score * 0.2)  # 高风险可能导致产量降低
    price_per_unit *= (1 - risk_score * 0.1)  # 高风险可能导致价格略微下降

    return sales_volume, yield_per_acre, cost_per_acre, price_per_unit, risk_score


# 处理水稻种植后的限制：水稻种完后的水浇地不能种第二季作物
def adjust_for_rice(land_crop_mapping, crops):
    for land, selected_crops in land_crop_mapping.items():
        if '水稻' in selected_crops and df4[df4['地块名称'] == land]['地块类型'].values[0] == '水浇地':
            land_crop_mapping[land] = ['水稻']  # 确保水稻种完后当年不再种其他作物
    return land_crop_mapping



def optimize_land_crop(land_crop_mapping, crops, season, year, previous_season_crop_mapping=None):
    decision_vars = {}
    objective_coeffs = []
    risk_coeffs = []
    A_ub = []
    b_ub = []
    previous_season_crops = {} if previous_season_crop_mapping is None else previous_season_crop_mapping

    for land, selected_crops in land_crop_mapping.items():
        for crop in selected_crops:
            decision_vars[(crop, land)] = 0
            crop_type = df3[df3['作物名称'] == crop]['作物类型'].values[0]
            sales_volume, yield_per_acre, cost_per_acre, price_per_unit, risk_score = generate_random_parameters(crop,
                                                                                                                 year,
                                                                                                                 crop_type)

            # 计算净收入和超产部分的滞销收入
            sales_volume_2023 = df2[df2['作物名称'] == crop]['销售量/斤'].values[0]
            excess_volume = sales_volume - sales_volume_2023
            if excess_volume > 0:
                discounted_price = 0.5 * df2[df2['作物名称'] == crop]['销售单价/(元/斤)'].values[0]
                net_revenue = (sales_volume_2023 * price_per_unit - cost_per_acre) + (
                            excess_volume * discounted_price - cost_per_acre)
            else:
                net_revenue = sales_volume * price_per_unit - cost_per_acre

            objective_coeffs.append(-net_revenue)
            risk_coeffs.append(risk_score)

    objective_coeffs = np.array(objective_coeffs)
    risk_coeffs = np.array(risk_coeffs)

    # 约束条件1: 总面积约束
    for land in land_crop_mapping.keys():
        constraint = np.zeros(len(decision_vars))
        for i, (crop, land_name) in enumerate(decision_vars.keys()):
            if land_name == land:
                constraint[i] = 1
        A_ub.append(constraint)
        b_ub.append(df4[df4['地块名称'] == land]['地块面积/亩'].values[0])

    # 约束条件2: 最小种植面积
    for land in land_crop_mapping.keys():
        min_area = 0.1 * df4[df4['地块名称'] == land]['地块面积/亩'].values[0]
        for crop in land_crop_mapping[land]:
            constraint = np.zeros(len(decision_vars))
            for i, (crop_name, land_name) in enumerate(decision_vars.keys()):
                if crop_name == crop and land_name == land:
                    constraint[i] = -1
            A_ub.append(constraint)
            b_ub.append(-min_area)

    # 约束条件：三年内至少种植一次豆类作物
    beans_crops = df3[df3['作物类型'].str.contains('粮食（豆类）')]['作物名称'].tolist()
    for land in land_crop_mapping.keys():
        constraint = np.zeros(len(decision_vars))
        for i, (crop, land_name) in enumerate(decision_vars.keys()):
            if land_name == land and crop in beans_crops:
                constraint[i] = -1
        A_ub.append(constraint)
        b_ub.append(0)

    # 约束条件4: 不可连续重茬种植约束
    for land in land_crop_mapping.keys():
        if land in previous_season_crops:
            prev_crop = previous_season_crops[land]
            constraint = np.zeros(len(decision_vars))
            for i, (crop, land_name) in enumerate(decision_vars):
                if land_name == land and crop == prev_crop:
                    constraint[i] = -1
            A_ub.append(constraint)
            b_ub.append(0)

    A_ub = np.array(A_ub)
    b_ub = np.array(b_ub)

    # 使用pulp求解线性规划问题
    prob = pulp.LpProblem("Crop_Optimization", pulp.LpMaximize)

    # 决策变量
    x = pulp.LpVariable.dicts("x", decision_vars.keys(), lowBound=0)

    # 目标函数：最大化收益并最小化风险
    prob += pulp.lpSum(
        [-objective_coeffs[i] * x[var] - 100 * risk_coeffs[i] * x[var] for i, var in enumerate(decision_vars.keys())])

    # 添加约束条件
    for i in range(len(A_ub)):
        prob += pulp.lpSum([A_ub[i][j] * x[var] for j, var in enumerate(decision_vars.keys())]) <= b_ub[i]

    # 求解问题
    prob.solve()

    # 构建优化结果的表格输出
    if pulp.LpStatus[prob.status] == 'Optimal':
        solution = {}
        for var in prob.variables():
            # 移除字符串中的下划线
            # print(var.name)
            var_name = var.name.replace('_', ' ')
            crop, land = eval(var_name[2:])
            if land not in solution:
                solution[land] = {}
            solution[land][crop] = var.varValue

        all_crops = sorted(set(df2['作物名称'].to_list()))
        results = pd.DataFrame(columns=['年', '季别', '地块名'] + all_crops)

        for land, crop_areas in solution.items():
            season_data = {'年': year, '季别': season, '地块名': land}
            for crop in all_crops:
                season_data[crop] = crop_areas.get(crop, 0)
            results = pd.concat([results, pd.DataFrame([season_data])], ignore_index=True)
        # print(f"{year}年{season}优化成功，生成结果表格。")
        return results, solution
    else:
        print(f"{year}年{season}优化失败，无法生成结果表格。")
        return None


# Step 6: 计算 2024~2030 年的结果
years = list(range(2024, 2031))
all_results = []

for year in years:
    # 每年随机选择作物
    land_crop_mapping_first_season = create_land_crop_mapping(land_types, crops_first_season, '第一季')
    land_crop_mapping_second_season = create_land_crop_mapping(land_types_second_season, crops_second_season, '第二季')

    # 调整水稻种植后的限制
    land_crop_mapping_second_season = adjust_for_rice(land_crop_mapping_second_season, crops_second_season)

    # 第一季
    results_first_season, first_season_solution = optimize_land_crop(
        land_crop_mapping_first_season, suitable_crops_first_season, '第一季', year
    )
    # 第二季
    results_second_season, second_season_solution = optimize_land_crop(
        land_crop_mapping_second_season, suitable_crops_second_season, '第二季', year, first_season_solution
    )

    # 合并两季结果
    if results_first_season is not None and results_second_season is not None:
        combined_results = pd.concat([results_first_season, results_second_season], ignore_index=True)
        all_results.append(combined_results)

# Step 7: 保存所有结果到 Excel 文件
if all_results:
    final_results = pd.concat(all_results, ignore_index=True)
    final_results.to_excel('2024至2030年农作物种植方案.xlsx', index=None)

# 显示生成的结果的前几行
final_results.head()

def monte_carlo_simulation(num_simulations):
    all_results = []
    for simulation in range(num_simulations):
        year_results = []
        for year in range(2024, 2031):
            # 每年随机选择作物
            land_crop_mapping_first_season = create_land_crop_mapping(land_types, crops_first_season, '第一季')
            land_crop_mapping_second_season = create_land_crop_mapping(land_types_second_season, crops_second_season, '第二季')

            # 调整水稻种植后的限制
            land_crop_mapping_second_season = adjust_for_rice(land_crop_mapping_second_season, crops_second_season)

            # 优化第一季
            results_first_season, first_season_solution = optimize_land_crop(
                land_crop_mapping_first_season, suitable_crops_first_season, '第一季', year
            )

            # 优化第二季
            results_second_season, second_season_solution = optimize_land_crop(
                land_crop_mapping_second_season, suitable_crops_second_season, '第二季', year, first_season_solution
            )

            # 合并两季结果
            if results_first_season is not None and results_second_season is not None:
                combined_results = pd.concat([results_first_season, results_second_season], ignore_index=True)
                year_results.append(combined_results)

        # 存储每次模拟的结果
        if year_results:
            all_results.append(pd.concat(year_results, ignore_index=True))
        print(f"第 {simulation + 1} 次模拟完成。")

    # 计算所有模拟的平均结果
    if all_results:
        average_results = pd.concat(all_results).groupby(['年', '季别', '地块名']).mean().reset_index()
        return average_results
    else:
        return None

# 修改monte_carlo_simulation(num)中的num，可以指定模拟次数，例如monte_carlo_simulation(5)表示进行5次模拟
final_results = monte_carlo_simulation(5)  # 进行100次模拟

final_results.head()

import pandas as pd
from xlsxwriter import Workbook

# 定义新的列名
new_columns = ['季别', '地块名', '黄豆', '黑豆', '红豆', '绿豆', '爬豆', '小麦', '玉米', '谷子', '高粱', '黍子', '荞麦',
               '南瓜',
               '红薯', '莜麦', '大麦', '水稻', '豇豆', '刀豆', '芸豆', '土豆', '西红柿', '茄子', '菠菜', '青椒', '菜花',
               '包菜',
               '油麦菜', '小青菜', '黄瓜', '生菜', '辣椒', '空心菜', '黄心菜', '芹菜', '大白菜', '白萝卜', '红萝卜',
               '榆黄菇',
               '香菇', '白灵菇', '羊肚菌']

# 创建一个 Pandas Excel writer 对象，并将每年的数据写入单独的工作表中
with pd.ExcelWriter('2024至2030年农作物种植方案Q3.xlsx', engine='xlsxwriter') as writer:
    for year in range(2024, 2031):
        # 获取该年份的数据
        year_data = final_results[final_results['年'] == year]

        # 删除 '年' 列，因不再需要
        year_data = year_data.drop(columns=['年'])

        # 重新排列列的顺序，确保按指定的 new_columns 顺序排列，并用0填充缺失列
        year_data = year_data.reindex(columns=new_columns, fill_value=0)

        # 将处理好的数据写入当前年份的工作表
        year_data.to_excel(writer, sheet_name=str(year), index=False)
