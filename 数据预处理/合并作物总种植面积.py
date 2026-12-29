import pandas as pd

# 读取作物总种植面积Excel表
total_area_df = pd.read_excel('作物总种植面积.xlsx')

# 读取附件2Excel表的第二个工作表
attachment2_df = pd.read_excel('../赛题/附件2.xlsx', sheet_name=1)

# 合并表格，按作物名称进行匹配
# 使用merge函数根据作物名称进行左连接，将总种植面积加入附件2的表格
merged_df = pd.merge(attachment2_df, total_area_df, on='作物名称', how='left')

# 将结果保存到新的Excel文件中
# 如果你想保存到原始文件，可以先读取整个Excel文件，然后更新其中的第二个工作表
with pd.ExcelWriter('附件2_更新.xlsx', engine='openpyxl', mode='a') as writer:
    merged_df.to_excel(writer, sheet_name='Sheet1', index=False)
