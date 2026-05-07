import pandas as pd

df = pd.read_csv("data/X_train.csv")

print(df["revenu_mensuel_MAD"].describe())