import pandas as pd
import numpy as np

import matplotlib.pyplot as plt
import seaborn as sns

from scipy import stats


df = pd.read_excel(r"C:\Users\venkatesh\Downloads\Master_HumanResources&_Recruitment_Data.xlsx")

# view 
print(df.head())
print(df.shape)
print(df.columns)


#stastical summary(mean, meadian, mode, std, min, max, quartiles)
print(df.describe())

#check for missing values
print(df.isnull().sum())

# fill missing values
'''numeric_columns = df.select_dtypes(include=np.number).columns

for column in numeric_columns:
    df[column] = df[column].fillna(df[column].median())'''

df["Age"] = df["Age"].fillna(df["Age"].median())

df["Salary"] = df["Salary"].fillna(df["Salary"].median())

df["Department"] = df["Department"].fillna("Unknown")

#remove duplicates 
df = df.drop_duplicates()

#correct data types


df["Salary"] = df["Salary"].astype(float)

#detect and remove outliers 
Q1 = df["Salary"].quantile(0.25)

Q3 = df["Salary"].quantile(0.75)

IQR = Q3 - Q1

lower = Q1 - 1.5 * IQR

upper = Q3 + 1.5 * IQR

outliers = df[(df["Salary"] < lower) | (df["Salary"] > upper)]

print(outliers)

df = df[(df["Salary"] >= lower) & (df["Salary"] <= upper)]

#clean 
df.to_excel(
    "Processed_HR_Data.xlsx",
    index=False
)

#visualization
plt.figure(figsize=(12,6))

sns.heatmap(df.isnull(), cbar=False)

plt.title("Missing Values")

plt.show()

#box plot
plt.figure(figsize=(6,5))

sns.boxplot(y=df["Salary"])

plt.title("Salary Outliers")

plt.show()

#save cleaned dataset
df.to_excel(
    "Processed_HR_Data.xlsx",
    index=False
)