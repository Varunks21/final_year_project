from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from werkzeug.utils import secure_filename
from fileanalysismodel import read_file_to_df, compute_metrics
from generating_scenario_model import generate_scenarios
from get_sector_wise_company_model import get_symbols_by_sector, predict
from rank_companies_model import rank_companies
import pandas as pd
import os
import json
import re
from uuid import uuid4

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-me")

# In-memory store for bulky per-session data to keep cookies small
DATA_STORE = {}

def get_data_store():
        """Return mutable store for current user, creating a sid if needed."""  
        sid = session.get("sid")
        if not sid:
                sid = str(uuid4())
                session["sid"] = sid
        store = DATA_STORE.setdefault(sid, {})
        return store


def parse_ranked_companies_response(response_text):
        """Extract and parse JSON from markdown-formatted response text, preserving text content."""
        if not response_text or not isinstance(response_text, str):
                return None
        
        result = {
                "text_before": "",
                "text_after": "",
                "json_data": None,
                "raw_response": response_text
        }
        
        try:
                json_start = None
                json_end = None
                
                # Try to find JSON in markdown code blocks (more flexible regex)
                json_match = re.search(r'```(?:json)?\s*(\{[\s\S]*?\})\s*```', response_text, re.DOTALL)
                if json_match:
                        json_str = json_match.group(1).strip()
                        json_start = json_match.start()
                        json_end = json_match.end()
                        # Extract text before and after
                        result["text_before"] = response_text[:json_start].strip()
                        result["text_after"] = response_text[json_end:].strip()
                        parsed = json.loads(json_str)
                else:
                        # Try to find JSON object directly (balanced braces)
                        brace_start = response_text.find('{')
                        if brace_start != -1:
                                brace_count = 0
                                json_end_pos = brace_start
                                for i in range(brace_start, len(response_text)):
                                        if response_text[i] == '{':
                                                brace_count += 1
                                        elif response_text[i] == '}':
                                                brace_count -= 1
                                                if brace_count == 0:
                                                        json_end_pos = i + 1
                                                        break
                                if brace_count == 0:
                                        json_str = response_text[brace_start:json_end_pos]
                                        json_start = brace_start
                                        json_end = json_end_pos
                                        # Extract text before and after
                                        result["text_before"] = response_text[:json_start].strip()
                                        result["text_after"] = response_text[json_end:].strip()
                                        parsed = json.loads(json_str)
                                else:
                                        # Fallback: try parsing the whole string
                                        parsed = json.loads(response_text)
                        else:
                                # If no JSON found, try parsing the whole string as JSON
                                parsed = json.loads(response_text)
                
                # Format numbers for display
                if isinstance(parsed, dict):
                        # Format required_amount at top level if present
                        if "required_amount" in parsed and parsed["required_amount"] is not None:
                                try:
                                        val = float(parsed["required_amount"])
                                        parsed["required_amount_formatted"] = f"{val:,.2f}"
                                except (ValueError, TypeError):
                                        pass
                        
                        # Format company-level fields
                        if "ranked_companies" in parsed and isinstance(parsed["ranked_companies"], list):
                                for company in parsed["ranked_companies"]:
                                        if isinstance(company, dict):
                                                # Format numeric fields
                                                for key in ["gross_profit", "revenue_growth", "market_cap", "required_amount"]:
                                                        if key in company and company[key] is not None:
                                                                try:
                                                                        val = float(company[key])
                                                                        if key == "revenue_growth":
                                                                                company[f"{key}_formatted"] = f"{val:.2f}%"
                                                                        else:
                                                                                company[f"{key}_formatted"] = f"{val:,.2f}"
                                                                except (ValueError, TypeError):
                                                                        pass
                
                # Store parsed JSON in result
                result["json_data"] = parsed
                
                # Merge JSON data into result for easier access
                if isinstance(parsed, dict):
                        for key, value in parsed.items():
                                result[key] = value
                
                return result
        except json.JSONDecodeError:
                # If parsing fails, return the original text with some structure
                result["parsed"] = False
                return result


@app.route("/") 
def root():
	return redirect(url_for("upload_page"))


@app.route("/upload", methods=["GET", "POST"])
def upload_page():
        store = get_data_store()
        if request.method == "POST":
                file = request.files.get("file")
                if file and file.filename != "":
                        # Save original filename before any modifications
                        original_filename = file.filename
                        # Reset file pointer to beginning
                        if hasattr(file, "seek"):
                                file.seek(0)
                        try:
                                # Read file using the original filename for type detection
                                df = read_file_to_df(file)
                                metrics = compute_metrics(df)
                                store["metrics"] = metrics
                        except Exception as e:
                                store["metrics"] = {"error": str(e)}
                return redirect(url_for("upload_page"))
        return render_template("upload.html", metrics=store.get("metrics"))


@app.route("/scenarios", methods=["GET", "POST"]) 
def scenarios_page():
	store = get_data_store()
	if request.method == "POST":
		company_name = request.form.get("company_name", "")
		sector = request.form.get("sector", "")
		description = request.form.get("description", "")
		if sector and description:
			try:
				scenarios_text = generate_scenarios(sector, description)
				session["company_name"] = company_name
				session["sector"] = sector
				session["description"] = description
				store["scenarios"] = scenarios_text
			except Exception as e:
				store["scenarios"] = f"Error: {e}"
		return redirect(url_for("scenarios_page"))
	return render_template("scenarios.html", scenarios=store.get("scenarios"))


@app.route("/select-scenario", methods=["GET", "POST"]) 
def select_scenario_page():
	store = get_data_store()
	if request.method == "POST":
		intested_sector = request.form.get("intested_sector", "")
		selected_scenario = request.form.get("selected_scenario", "")
		session["intested_sector"] = intested_sector
		session["selected_scenario"] = selected_scenario
		try:
			all_companies = get_symbols_by_sector(intested_sector)
			store["all_companies"] = all_companies
		except Exception as e:
			store["all_companies"] = []
			session["predict_error"] = str(e)
		return redirect(url_for("select_scenario_page"))
	return render_template("select_scenario.html")


@app.route("/predict", methods=["GET", "POST"]) 
def predict_page():
	store = get_data_store()
	if request.method == "POST":
		mode = request.form.get("mode", "high_growth")
		threshold = request.form.get("threshold", "0")
		try:
			threshold_val = float(threshold)
		except:
			threshold_val = 0.0
		all_companies = store.get("all_companies", [])
		sector = session.get("intested_sector", "")
		try:
			predicted = predict(all_companies, mode, sector, threshold_val)
			session["mode"] = mode
			session["threshold"] = threshold_val
			store["predicted_companies"] = predicted
		except Exception as e:
			store["predicted_companies"] = []
			session["predict_error"] = str(e)
		return redirect(url_for("predict_page"))
	return render_template("predict.html", predicted_companies=store.get("predicted_companies"))


@app.route("/rank", methods=["GET", "POST"])
def rank_page():
        store = get_data_store()
        metrics = store.get("metrics", {}) or {}
        
        if request.method == "POST":
                # Get values from form, or use computed values from metrics if form is empty
                bank_balance_input = request.form.get("bank_balance", "")
                yearly_expenditure_input = request.form.get("yearly_expenditure", "")
                
                # Use form input if provided, otherwise use computed values from metrics
                if bank_balance_input and bank_balance_input.strip():
                        try:
                                bb = float(bank_balance_input)
                        except:
                                bb = metrics.get("bank_balance", 0.0)
                else:
                        bb = metrics.get("bank_balance", 0.0)
                
                if yearly_expenditure_input and yearly_expenditure_input.strip():
                        try:
                                ye = float(yearly_expenditure_input)
                        except:
                                ye = metrics.get("yearly_expenditure", 0.0)
                else:
                        ye = metrics.get("yearly_expenditure", 0.0)
                
                # Update metrics with the values to be used (form overrides computed)
                if isinstance(metrics, dict):
                        metrics["bank_balance"] = bb
                        metrics["yearly_expenditure"] = ye
                        store["metrics"] = metrics
                
                predicted_companies = store.get("predicted_companies", [])      
                try:
                        ranked_response = rank_companies(
                                session.get("mode"),
                                predicted_companies,
                                session.get("company_name", ""),
                                session.get("description", ""),
                                session.get("selected_scenario", ""),
                                store.get("metrics", {}),
                        )
                        # Parse the JSON from the markdown response
                        parsed_ranked = parse_ranked_companies_response(ranked_response)
                        store["ranked"] = parsed_ranked if parsed_ranked else {"raw_response": ranked_response}
                        store["ranked_raw"] = ranked_response  # Keep original for fallback
                except Exception as e:
                        store["ranked"] = None
                        store["ranked_raw"] = None
                        session["rank_error"] = str(e)
                return redirect(url_for("rank_page"))
        
        # For GET request, pass metrics with computed values
        return render_template("rank.html", metrics=metrics, ranked_companies=store.get("ranked"))


@app.route("/results", methods=["GET"]) 
def results_page():
	store = get_data_store()
	return render_template(
		"results.html",
		metrics=store.get("metrics"),
		scenarios=store.get("scenarios"),
		predicted_companies=store.get("predicted_companies"),
		ranked_companies=store.get("ranked"),
	)


if __name__ == "__main__":
	port = int(os.environ.get("PORT", 5000))
	app.run(host="0.0.0.0", port=port, debug=True)
