
import pandas as pd
df = pd.read_csv('data/application_train_clean.csv')
print('OCCUPATION_TYPE uniques :')
print(df['OCCUPATION_TYPE'].value_counts().to_string())
print()
print('NAME_INCOME_TYPE uniques :')
print(df['NAME_INCOME_TYPE'].value_counts().to_string())
print()
print('ORGANIZATION_TYPE uniques :')
print(df['ORGANIZATION_TYPE'].value_counts().to_string())
