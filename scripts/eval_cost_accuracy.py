"""
eval_cost_accuracy.py: measure the Technical Win in the README.

Compares two ways of answering "what does this trip cost per person?" on the same cases:
    BASELINE  the LLM does the arithmetic itself (the lesson 04 prompt)
    TOOL      the cost tool does it (src/trip_mcp_server.compute_trip_cost)
Ground truth is the tool's exact result; an LLM answer counts as correct if it is within ₹1.

Usage (needs OPENAI_API_KEY in .env and the project dependencies):
    python scripts/eval_cost_accuracy.py            # 30 cases
    python scripts/eval_cost_accuracy.py --n 100
Paste the printed numbers into the README's "Technical win" table.
"""
import argparse
import os
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))
import conftest  # noqa: E402,F401  (stubs mcp/pydantic if missing)
import trip_mcp_server as server  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from langchain_core.output_parsers import StrOutputParser  # noqa: E402
from langchain_core.prompts import ChatPromptTemplate  # noqa: E402
from langchain_openai import ChatOpenAI  # noqa: E402

load_dotenv(ROOT / ".env")

# Same prompt as src/trip_04_llm_chain.py
PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a trip planner for a group of friends.

Given these numbers, compute the cost per person step by step.

Rules:
  Rooms needed     = people / 2, rounded UP (one room fits 2 people)
  Stay share       = rooms needed * room price per night * nights / people
  Food and fun     = daily spend per person * nights
  Cost per person  = travel cost + stay share + food and fun

End your response with exactly:
COST_PER_PERSON: <number>"""),
    ("human", "Place: {place}\nFriends: {people}\nNights: {nights}\n"
              "Room price per night: ₹{room_price_per_night}\n"
              "Travel cost per person (return): ₹{travel_cost_per_person}\n"
              "Daily spend per person: ₹{daily_spend_per_person}"),
])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=30)
    n = ap.parse_args().n

    llm = ChatOpenAI(model=os.getenv("OPENAI_MODEL", "gpt-6-luna"), reasoning_effort="none")
    chain = PROMPT | llm | StrOutputParser()
    rng = random.Random(42)                       # fixed seed: same cases every run
    places = [p["place_id"] for p in server.list_destinations()]

    correct = 0
    for i in range(n):
        rec = server.db_lookup(rng.choice(places))
        people, nights = rng.randint(2, 9), rng.randint(1, 6)
        truth = server.compute_trip_cost(rec["travel_cost_per_person"], rec["room_price_per_night"],
                                         rec["daily_spend_per_person"], people, nights)["total_per_person"]
        out = chain.invoke({"place": rec["name"], "people": people, "nights": nights,
                            "room_price_per_night": int(rec["room_price_per_night"]),
                            "travel_cost_per_person": int(rec["travel_cost_per_person"]),
                            "daily_spend_per_person": int(rec["daily_spend_per_person"])})
        m = re.search(r"COST_PER_PERSON:\s*₹?\s*([\d,]+(?:\.\d+)?)", out)
        got = float(m.group(1).replace(",", "")) if m else None
        ok = got is not None and abs(got - truth) <= 1
        correct += ok
        print(f"{i+1:>3}. {rec['name']:<12} {people} ppl {nights}n  truth={truth:<9} llm={got}  {'ok' if ok else 'WRONG'}")

    print(f"\nLLM-only accuracy: {correct}/{n} = {100*correct/n:.0f}%")
    print(f"Tool accuracy    : {n}/{n} = 100% (it is the ground truth)")


if __name__ == "__main__":
    main()
