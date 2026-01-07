# import pandas as pd

# file_path = "C:\\Users\\varsh\\Downloads\\linked_\\linked.csv"
# chunksize = 1000000  # adjust as needed

# for i, chunk in enumerate(pd.read_csv(file_path, chunksize=chunksize)):
#     print(f"Chunk {i} loaded, shape: {chunk.shape}")
#     # Example: process/filter each chunk
#     # chunk = chunk[chunk["column_name"] == "some_value"]


import pandas as pd

file_path = "C:\\Users\\varsh\\Downloads\\linked_\\linked.csv"
# chunksize = 100000  # you can adjust this based on memory

# for i, chunk in enumerate(pd.read_csv(file_path, chunksize=chunksize)):
#     print(f"\n--- Chunk {i} loaded, shape: {chunk.shape} ---")
#     print(chunk.head(5))  # show only the top 5 rows
#     # If you only want to see the first chunk, uncomment the next line:
#     # break


# Read only the first 5 rows
df = pd.read_csv(file_path, nrows=5)

# Display column names and first 5 rows
print("📋 Column Names:\n", df.columns.tolist())
print("\n🔹 First 5 Rows of Data:")
print(df)
