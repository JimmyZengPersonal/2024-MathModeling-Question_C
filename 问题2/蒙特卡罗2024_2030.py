import pandas as pd
import numpy as np

# 读取2023年农作物数据
data_2023 = pd.read_excel('../数据预处理/合并附件1_2.xlsx')

# 将需要的数值列转换为浮点数，处理可能的非数值数据
data_2023['预计销售量/斤'] = pd.to_numeric(data_2023['预计销售量/斤'], errors='coerce')
data_2023['亩产量/斤'] = pd.to_numeric(data_2023['亩产量/斤'], errors='coerce')
data_2023['种植成本/(元/亩)'] = pd.to_numeric(data_2023['种植成本/(元/亩)'], errors='coerce')
data_2023['平均销售单价/(元/斤)'] = pd.to_numeric(data_2023['平均销售单价/(元/斤)'], errors='coerce')

# 初始化结果DataFrame
results = pd.DataFrame()

# 设定增长/变化率范围
sales_growth_grain = (0.05, 0.10)  # 小麦和玉米的销售量增长率
sales_var_other = (-0.05, 0.05)    # 其他作物的销售量变化率
yield_var = (-0.10, 0.10)          # 亩产量变化范围
cost_growth = 0.05                 # 种植成本年均增长5%
price_growth_vegetable = 0.05      # 蔬菜类作物销售价格年均增长5%
price_decline_mushroom = (-0.05, -0.01)  # 食用菌类销售价格年均下降1%~5%
price_decline_special = -0.05      # 羊肚菌销售价格年均下降5%

# 设置随机数种子以确保每次运行一致
np.random.seed(42)

# 蒙特卡罗模拟预测
for idx, row in data_2023.iterrows():
    crop_type = row['作物类型']
    crop_name = row['作物名称']
    crop_code = row['作物编号']
    field_name = row['地块类型']

    # 2023年的数据
    sales_2023 = row['预计销售量/斤']
    yield_2023 = row['亩产量/斤']
    cost_2023 = row['种植成本/(元/亩)']
    price_2023 = row['平均销售单价/(元/斤)']

    # 确保所有数值都是浮点数
    sales_2023 = float(sales_2023) if pd.notnull(sales_2023) else 0
    yield_2023 = float(yield_2023) if pd.notnull(yield_2023) else 0
    cost_2023 = float(cost_2023) if pd.notnull(cost_2023) else 0
    price_2023 = float(price_2023) if pd.notnull(price_2023) else 0

    # 初始化基础数据为2023年数据
    current_sales = sales_2023
    current_yield = yield_2023
    current_cost = cost_2023
    current_price = price_2023

    # 预测 2024-2030 年的数据
    for year in range(2024, 2031):
        # 销量预测
        if crop_type == '粮食作物':
            sales_growth_rate = np.random.uniform(*sales_growth_grain)
        else:
            sales_growth_rate = np.random.uniform(*sales_var_other)

        sales_pred = current_sales * (1 + sales_growth_rate)

        # 亩产量预测
        yield_growth_rate = np.random.uniform(*yield_var)
        yield_pred = current_yield * (1 + yield_growth_rate)

        # 种植成本预测
        cost_pred = current_cost * (1 + cost_growth)

        # 销售价格预测
        if crop_type == '蔬菜作物':
            price_pred = current_price * (1 + price_growth_vegetable)
        elif crop_name == '羊肚菌':
            price_pred = current_price * (1 + price_decline_special)
        elif crop_type == '食用菌':
            price_decline_rate = np.random.uniform(*price_decline_mushroom)
            price_pred = current_price * (1 + price_decline_rate)
        else:
            price_pred = current_price  # 粮食作物价格保持稳定

        # 将结果加入到结果DataFrame中
        new_row = {
            '地块类型': field_name,
            '作物编号': crop_code,
            '作物名称': crop_name,
            '年份': year,
            '预计销售量': sales_pred,
            '预计亩产量': yield_pred,
            '预计种植成本': cost_pred,
            '预计销售价格': price_pred
        }

        # 使用pd.concat而不是append
        results = pd.concat([results, pd.DataFrame([new_row])], ignore_index=True)

        # 更新基础数据为当前年的预测数据，为下一年做准备
        current_sales = sales_pred
        current_yield = yield_pred
        current_cost = cost_pred
        current_price = price_pred

# 将结果保存到Excel文件中
results.to_excel('2024_2030农作物预测结果.xlsx', index=False)

print("蒙特卡罗预测已完成，结果已保存。")
