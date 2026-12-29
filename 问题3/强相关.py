import pandas as pd
import numpy as np
import seaborn as sns
import matplotlib.pyplot as plt

# 设置 matplotlib 使用中文字体
from matplotlib import rcParams

rcParams['font.sans-serif'] = ['SimHei']  # 设置中文字体
rcParams['axes.unicode_minus'] = False  # 解决负号 '-' 显示问题

# 读取数据
df = pd.read_excel('../问题2/2024_2030农作物预测结果.xlsx')

# 数据预处理
n_crops = 41  # 假设有41种作物
years = df['年份'].unique()

# 初始化价格和销量矩阵
P = np.zeros((len(years), n_crops))
Q = np.zeros((len(years), n_crops))

for i, year in enumerate(years):
    year_data = df[df['年份'] == year]
    for _, row in year_data.iterrows():
        crop_index = int(row['作物编号']) - 1  # 作物编号从1开始，调整为0索引
        P[i, crop_index] = row['预计销售价格']
        Q[i, crop_index] = row['预计销售量']

# 计算价格和销量的相关性矩阵
price_corr_matrix = np.corrcoef(P, rowvar=False)
sales_corr_matrix = np.corrcoef(Q, rowvar=False)

# 输出相关性矩阵
print("价格相关性矩阵:")
print(price_corr_matrix)
print("\n销量相关性矩阵:")
print(sales_corr_matrix)


# 找出强相关性的作物对
def find_strongly_correlated_pairs(corr_matrix, threshold=0.7):
    pairs = []
    num_crops = corr_matrix.shape[0]

    for i in range(num_crops):
        for j in range(i + 1, num_crops):
            if abs(corr_matrix[i, j]) > threshold:
                pairs.append((i + 1, j + 1, corr_matrix[i, j]))  # 使用作物编号从1开始

    return pairs


# 找出价格和销量中强相关性的作物对
price_strong_pairs = find_strongly_correlated_pairs(price_corr_matrix, threshold=0.7)
sales_strong_pairs = find_strongly_correlated_pairs(sales_corr_matrix, threshold=0.7)

# 输出强相关性的作物对
print("\n强相关的价格作物对:")
for pair in price_strong_pairs:
    print(f"作物 {pair[0]} 和 作物 {pair[1]} - 相关性: {pair[2]:.2f}")

print("\n强相关的销量作物对:")
for pair in sales_strong_pairs:
    print(f"作物 {pair[0]} 和 作物 {pair[1]} - 相关性: {pair[2]:.2f}")

# 可视化价格相关性矩阵
plt.figure(figsize=(12, 8))
sns.heatmap(price_corr_matrix, annot=True, cmap='coolwarm', xticklabels=range(1, n_crops + 1),
            yticklabels=range(1, n_crops + 1))
plt.title('价格相关性矩阵')
plt.xlabel('作物编号')
plt.ylabel('作物编号')
plt.show()

# 可视化销量相关性矩阵
plt.figure(figsize=(12, 8))
sns.heatmap(sales_corr_matrix, annot=True, cmap='coolwarm', xticklabels=range(1, n_crops + 1),
            yticklabels=range(1, n_crops + 1))
plt.title('销量相关性矩阵')
plt.xlabel('作物编号')
plt.ylabel('作物编号')
plt.show()

# 将相关性矩阵转换为 DataFrame
price_corr_df = pd.DataFrame(price_corr_matrix, index=range(1, n_crops + 1), columns=range(1, n_crops + 1))
sales_corr_df = pd.DataFrame(sales_corr_matrix, index=range(1, n_crops + 1), columns=range(1, n_crops + 1))

# 创建一个 Excel writer 对象，保存到文件
with pd.ExcelWriter('作物价格和销量相关性分析结果.xlsx') as writer:
    # 将价格相关性矩阵写入Excel
    price_corr_df.to_excel(writer, sheet_name='价格相关性矩阵')
    # 将销量相关性矩阵写入Excel
    sales_corr_df.to_excel(writer, sheet_name='销量相关性矩阵')

    # 强相关的价格作物对
    price_strong_pairs_df = pd.DataFrame(price_strong_pairs, columns=['作物1', '作物2', '相关性'])
    price_strong_pairs_df.to_excel(writer, sheet_name='强相关的价格作物对', index=False)

    # 强相关的销量作物对
    sales_strong_pairs_df = pd.DataFrame(sales_strong_pairs, columns=['作物1', '作物2', '相关性'])
    sales_strong_pairs_df.to_excel(writer, sheet_name='强相关的销量作物对', index=False)

print("相关性矩阵和强相关性作物对已成功导出到 Excel 文件.")
