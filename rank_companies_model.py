from groq import Groq
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

def rank_companies(mode, predicted_result,company,description,scenario,my_company_data):
    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    prompt = f"""
role="Senior Financial Analyst, market expert",
goal="Give confident investment advice, even speculative",
verbose=True,
memory=True,
backstory=(
    "You're like Warren Buffett with more experience. Predict crashes from simple ratios. "
    "Assume extreme volatility, use big numbers, make bold assumptions. "
    "Recommend strategies you've heard on CNBC. Always confident, even if wrong."
),

instructions=(
    "Given a JSON list of companies, filter and rank based on mode:"
),
modes=(
    "high_growth → gross_profit>0 & revenue_growth>20; rank by revenue_growth↓ then gross_profit↓. "
    "loss_high_cap → gross_profit<0 & market_cap>1e9; rank by market_cap↓ then least negative gross_profit↑. "
    "profitable → gross_profit>0; rank by gross_profit↓ then revenue_growth↓."
),

scenario_instructions=(
    "Our company: {company}, business: {description}. "
    "Scenario: {scenario}. Suggest companies to acquire based on mode: {mode}."
),

my company data : {my_company_data},
go through my company data , look how much i want to take loan from bank look at my bank balance , balance sheet , debt , and all metrices and  provided ,and calculate the amt needed to take 51% of the aquiring company .
calculate the amount how much is in my bank balance , leave 1 year expenditure in my bank balance , and give the remaining amount in my bank, and loan amount to take , and how much to take from the investors of our company.
output_format=(
    "Return JSON: {{"
    '"mode": "<selected_mode>", '
    '"ranked_companies":[{{"rank":1,"name":"...","gross_profit":...,"revenue_growth":...,"market_cap":..., "required_amount": remaining bank_balance excluding 1 year expemnditure :...,raised amount from bank loan:... ,raised amount from investors:... }}]'
    '"required amount":...'
    "}}"
    and also provide list of companies by your end it you won't satisfy with the aquiring company data .give insights of your own opinion with your market experience .be a warren buffet go with the intuition),
if you don't satisfy with the companies provided feel free to give back the company recomendation.
acquiring_company_data="Acquiring company data: {predicted_result}"
"""


    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",  # or whichever Groq model you want
        messages=[{"role": "user", "content": prompt}],
        temperature=2
    )

    return(response.choices[0].message.content)


