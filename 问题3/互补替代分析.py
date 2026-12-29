import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_squared_error
import joblib
import matplotlib

# 设置字体为支持中文字符的字体
matplotlib.rcParams['font.sans-serif'] = ['SimHei']  # 或其他支持中文的字体

# 读取历史数据表格
data = pd.read_excel("../问题2/2024_2030农作物预测结果.xlsx")

# 显示数据前几行，确保读取正确
print(data.head())

# 数据可视化: 查看“预计销售量”和其他变量的关系
plt.figure(figsize=(12, 6))
sns.pairplot(data[['预计销售量', '预计种植成本', '预计销售价格']])
# sns.pairplot(data[['预计销售量', '预计亩产量', '预计种植成本', '预计销售价格']])
plt.show()

# 提取相关变量，包括分类特征作物编号
X = data[['作物编号', '预计种植成本', '预计销售价格']]  # 自变量
# X = data[['作物编号', '预计亩产量', '预计种植成本', '预计销售价格']]  # 自变量
y = data['预计销售量']  # 目标变量（销售量）

# 将作物编号作为分类特征转换为虚拟变量（独热编码）
X = pd.get_dummies(X, columns=['作物编号'])

# 拆分数据集为训练集和测试集
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# 创建线性回归模型
model = LinearRegression()

# 拟合模型
model.fit(X_train, y_train)

# 预测
y_pred = model.predict(X_test)

# 评估模型
mse = mean_squared_error(y_test, y_pred)
print(f"Mean Squared Error: {mse:.2f}")

# 输出回归系数
print("模型系数:")
for feature, coef in zip(X.columns, model.coef_):
    print(f"{feature}: {coef:.2f}")

# 可视化预测结果
plt.figure(figsize=(10, 6))
plt.scatter(y_test, y_pred, color='blue', label='预期和现实对比')
plt.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'r--', lw=2, label='理想拟合度')
plt.xlabel('实际销售量')
plt.ylabel('预期销售量')
plt.title('实际销售量和预期销售量对比')
plt.legend()
plt.show()

# 保存模型
joblib.dump(model, 'crop_sales_prediction_model.pkl')

# 加载模型
# model = joblib.load('crop_sales_prediction_model.pkl')
