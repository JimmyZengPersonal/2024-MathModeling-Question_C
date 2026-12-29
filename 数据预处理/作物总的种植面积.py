import pandas as pd

# 读取Excel文件
file_path = '../赛题/附件2.xlsx'  # 请确保文件路径正确
df = pd.read_excel(file_path)

# 假设作物名称在C列，种植面积在E列
# 我们可以通过列的字母编号来获取这些列的数据
crop_names = df.iloc[:, 2]  # C列，Python索引从0开始
planting_areas = df.iloc[:, 4]  # E列

# 创建一个新的DataFrame来存储这些数据
data = pd.DataFrame({
    '作物名称': crop_names,
    '种植面积/亩': planting_areas
})

# 计算每种作物的总种植面积
total_area = data.groupby('作物名称')['种植面积/亩'].sum().reset_index()

# 重命名列以更直观
total_area.rename(columns={'作物名称': '作物', '种植面积/亩': '总种植面积'}, inplace=True)

# 保存到Excel文件
total_area.to_excel('作物总种植面积.xlsx', index=False)

print("数据已保存到 '作物总种植面积.xlsx'")