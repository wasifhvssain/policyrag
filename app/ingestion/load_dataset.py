from datasets import load_dataset

dataset = load_dataset(
    "rajpurkar/squad_v2",
    split="train[:1000]"
)

dataset.to_json("data1000.jsonl")