import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
from scipy.stats import pearsonr
import matplotlib.pyplot as plt

# 设置 matplotlib 使用中文字体
from matplotlib import rcParams
rcParams['font.sans-serif'] = ['SimHei']  # 设置中文字体
rcParams['axes.unicode_minus'] = False  # 解决负号 '-' 显示问题

# 读取数据
df = pd.read_excel('../问题2/2024_2030农作物预测结果.xlsx')  # 替换为你的数据文件路径

# 查看前几行数据，检查是否读取正确
print(df.head())

# 对每个作物品类分别进行相关性分析
crop_types = df['作物品类'].unique()

for crop_type in crop_types:
    print(f'\n作物品类: {crop_type}')

    # 筛选出该品类的作物数据
    crop_data = df[df['作物品类'] == crop_type]

    # 提取需要分析的字段
    sales_volume = crop_data['预计销售量']
    planting_cost = crop_data['预计种植成本']
    sales_price = crop_data['预计销售价格']

    # 计算相关性系数
    corr_sales_price, _ = pearsonr(sales_volume, sales_price)
    corr_cost_sales, _ = pearsonr(planting_cost, sales_volume)
    corr_cost_price, _ = pearsonr(planting_cost, sales_price)

    print(f"预计销售量与预计销售价格的相关性: {corr_sales_price:.2f}")
    print(f"预计种植成本与预计销售量的相关性: {corr_cost_sales:.2f}")
    print(f"预计种植成本与预计销售价格的相关性: {corr_cost_price:.2f}")

    # 绘制相关性热力图
    corr_matrix = crop_data[['预计销售量', '预计种植成本', '预计销售价格']].corr()
    sns.heatmap(corr_matrix, annot=True, cmap='coolwarm')
    plt.title(f'{crop_type} 的相关性矩阵')
    plt.show()
