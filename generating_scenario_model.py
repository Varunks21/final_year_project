from groq import Groq
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


def generate_scenarios(sector, description):
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    prompt = f"""
You are an intelligent business strategy advisor.

Company sector: {sector}
Company description: {description}

Your task is to identify collaboration opportunities for a company in the {sector} sector, considering both intra-sector and inter-sector collaborations depending upon what the company does {description}.

---

### Task:

1. Consider the following **fixed universe of sectors**:

- Basic Materials
- Financial Services
- Technology
- Industrials
- Energy
- Healthcare
- Consumer Cyclical
- Consumer Defensive
- Utilities
- Communication Services
- Real Estate

---

2. First, give **intra-sector collaboration opportunities** (how companies in the same sector can help this company grow).  
   - At least 3 unique scenarios.

3. Then, check for **inter-sector collaboration opportunities** with *all of the other sectors above*.  
   - If collaboration makes sense, give 2–3 sentences explaining the realistic scenario.  
   - If no strong synergy, say: **"Minimal or no direct collaboration opportunity."**

4. Clearly explain **how each collaboration benefits the company**  
   (reduces costs, expands markets, adds technology, mitigates risks, improves efficiency, etc.).

---

### Output format:

### Intra-Sector Collaborations ({sector}):
* Scenario 1: ...
* Scenario 2: ...
* Scenario 3: ...

### Inter-Sector Collaborations:
- {sector} + Basic Materials: ...
- {sector} + Financial Services: ...
- {sector} + Technology: ...
- {sector} + Industrials: ...
- {sector} + Energy: ...
- {sector} + Healthcare: ...
- {sector} + Consumer Cyclical: ...
- {sector} + Consumer Defensive: ...
- {sector} + Utilities: ...
- {sector} + Communication Services: ...
- {sector} + Real Estate: ...
"""


    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",  # Best for structured reasoning
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content
