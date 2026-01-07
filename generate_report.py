from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors

def generate_report(session_data, filename="report.pdf"):
    doc = SimpleDocTemplate(filename, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    elements.append(Paragraph("Financial Acquisition & Investment Report", styles['Title']))
    elements.append(Spacer(1, 20))

    # Scenario
    elements.append(Paragraph(f"<b>Selected Scenario:</b> {session_data['scenario']}", styles['Normal']))
    elements.append(Spacer(1, 12))

    # Financial metrics
    metrics = session_data['metrics']
    data = [[k, v] for k, v in metrics.items()]
    table = Table(data, hAlign="LEFT")
    table.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.grey),
                               ("TEXTCOLOR",(0,0),(-1,0),colors.whitesmoke),
                               ("ALIGN",(0,0),(-1,-1),"CENTER"),
                               ("BOX",(0,0),(-1,-1),1,colors.black)]))
    elements.append(table)
    elements.append(Spacer(1, 12))

    # Suggested companies
    elements.append(Paragraph("<b>Suggested Companies:</b>", styles['Heading2']))
    for c in session_data['companies']:
        print(c)
        #  elements.append(Paragraph(f"- {c['name']} (Share Price: {c['price']}, Rank: {c['rank']})", styles['Normal']))

    # elements.append(Spacer(1, 20))

    # Charts
    # for chart in session_data['charts']:
    #     elements.append(Image(chart, width=400, height=250))
    #     elements.append(Spacer(1, 12))

    # Save PDF
    doc.build(elements)
    return filename
