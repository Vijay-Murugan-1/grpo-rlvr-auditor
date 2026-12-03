import json
import os
import random
from datasets import load_dataset

def format_prompt(task_description: str, signature_hint: str) ->str:
    """
    Formats a clean instruction prompt that enforces <thhink>
    reasoning and a single ```python``` block, while showing
    one example assertion so the model knows the exact function name.
    """
    return (
        "Write a Python function to solve the following problem. "
        "Reason step-by-step inside <think>...</think> tags, then provide"
        "your final solution inside a single ```python``` code block.\n\n"
        f"Problem: {task_description}\n"
        f"Example test case: {signature_hint}"
    )

def prepare_mbpp_splits(output_dir :str ="data",train_size : int =300, seed: int =42):
    """
    Loads MBPP(sanitized), splits assertions into public vs. hidden tests,
    and saves train.jsonl and eval.jsonl.
    """
    # Load the sanitized config (~427 clean tasks) and merge all splits before re-splitting cleanly
    raw =load_dataset("google-research-datasets/mbpp","sanitized")
    all_rows = []
    for split_name in raw.keys():
        all_rows.extend(list(raw[split_name]))

    processed = []
    for row in all_rows:
        tests = row["test_list"]
        if len(tests) < 2:
            continue
        # Prepend any required imports (e.g., 'import math') to the test scripts
        imports_prefix = "\n".join(row.get("test_imports",[]))
        if imports_prefix:
            imports_prefix +="\n"
        # 1. Split assertions into public (seen during RL) vs. hidden (holdout evaluation)
        public_list = tests[:-1]
        hidden_list = tests[-1:]
        # 2. Join each list into executable test scripts with required imports
        public_tests = imports_prefix + "\n".join(public_list)
        hidden_tests = imports_prefix + "\n".join(hidden_list)
        # Build the formatted prompt using task description and first assertion as signature hint
        formatted_prompt = format_prompt(row["prompt"], tests[0])

        # 3. Store structured task record
        processed.append(
            {
                "task_id": row["task_id"],
                "prompt": formatted_prompt,
                "public_tests": public_tests,
                "hidden_tests": hidden_tests,
            }
        )

    # Deterministic shuffle and train/eval split
    random.Random(seed).shuffle(processed)
    train_data = processed[:train_size]
    eval_data = processed[train_size:]

    os.makedirs(output_dir, exist_ok=True)
    for name, subset in [("train.jsonl", train_data), ("eval.jsonl", eval_data)]:
        path = os.path.join(output_dir, name)
        with open(path, "w", encoding="utf-8") as f:
            for item in subset:
                f.write(json.dumps(item) + "\n")
        print(f"Saved {len(subset)} tasks -> {path}")
            
if __name__ == "__main__":
    prepare_mbpp_splits()