import pandas as pd

# 文件路径
file2_path = '合并后的数据.xlsx'

# 读取Excel文件中的第二张表
sheet2_data = pd.read_excel(file2_path, sheet_name=0)

# 定义一个函数，用于从销售价格范围中提取平均销售价格
def extract_avg_price(price_range):
    if isinstance(price_range, str) and '-' in price_range:
        low, high = map(float, price_range.split('-'))
        return (low + high) / 2  # 计算平均值
    else:
        return float(price_range)  # 如果只有一个价格值，直接返回该值

# 计算每一行的平均销售价格
sheet2_data['平均销售单价/(元/斤)'] = sheet2_data['销售单价/(元/斤)'].apply(extract_avg_price)

# 将结果保存回一个新的Excel文件中
output_file_path = '合并_平均销售价格计算结果.xlsx'
sheet2_data.to_excel(output_file_path, index=False)

output_file_path
