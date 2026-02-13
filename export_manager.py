from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.lib.units import cm
import pandas as pd
from docx import Document
from datetime import datetime
import os

class ExportManager:
    def generate_pdf(self, clinic_name, logo_path, patient_data, items, total, ref_code, filename="cotizacion.pdf"):
        c = canvas.Canvas(filename, pagesize=A4)
        width, height = A4
        
        primary_color = colors.HexColor("#2C3E50")
        text_color = colors.black

        # --- LOGO Y ENCABEZADO ---
        logo_drawn = False
        if logo_path and os.path.exists(logo_path):
            try:
                c.drawImage(logo_path, 2*cm, height - 5*cm, width=4*cm, height=4*cm, mask='auto', preserveAspectRatio=True)
                logo_drawn = True
            except: pass

        text_x = 7*cm if logo_drawn else 2*cm
        
        c.setFillColor(primary_color)
        c.setFont("Helvetica-Bold", 26)
        c.drawString(text_x, height - 2.5*cm, clinic_name)
        
        c.setFont("Helvetica", 12)
        c.setFillColor(colors.gray)
        c.drawString(text_x, height - 3.2*cm, "Presupuesto de Servicios Médicos")
        
        # REFERENCIA (Ahora usa el codigo de la BD)
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 10)
        c.drawRightString(width - 2*cm, height - 2*cm, f"FECHA: {datetime.now().strftime('%d/%m/%Y')}")
        c.drawRightString(width - 2*cm, height - 2.5*cm, f"REF: {ref_code}") 

        # --- DATOS PACIENTE ---
        box_y = height - 6.5*cm
        c.setStrokeColor(primary_color)
        c.setLineWidth(1)
        c.roundRect(2*cm, box_y, width - 4*cm, 1.5*cm, 4, stroke=1, fill=0)
        
        c.setFont("Helvetica-Bold", 11)
        c.drawString(2.5*cm, box_y + 0.9*cm, "PACIENTE:")
        c.setFont("Helvetica", 11)
        c.drawString(4.8*cm, box_y + 0.9*cm, patient_data['name'])
        
        c.setFont("Helvetica-Bold", 11)
        c.drawString(2.5*cm, box_y + 0.3*cm, "DOCUMENTO:")
        c.setFont("Helvetica", 11)
        c.drawString(5.5*cm, box_y + 0.3*cm, patient_data['doc'])

        # --- TABLA ---
        y = height - 8*cm
        x_positions = [2*cm, 11*cm, 13*cm, 16*cm]
        
        c.setFillColor(primary_color)
        c.rect(2*cm, y, width - 4*cm, 0.8*cm, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(x_positions[0] + 0.2*cm, y + 0.25*cm, "DESCRIPCIÓN")
        c.drawRightString(x_positions[1] + 1.8*cm, y + 0.25*cm, "CANT")
        c.drawRightString(x_positions[2] + 2.8*cm, y + 0.25*cm, "P. UNIT")
        c.drawRightString(x_positions[3] + 2.8*cm, y + 0.25*cm, "SUBTOTAL")
        
        y -= 0.8*cm
        c.setFillColor(text_color)
        c.setFont("Helvetica", 10)
        
        for i, item in enumerate(items):
            if i % 2 == 0:
                c.setFillColor(colors.HexColor("#F9F9F9"))
                c.rect(2*cm, y - 0.6*cm, width - 4*cm, 0.6*cm, fill=1, stroke=0)
                c.setFillColor(text_color)

            name = item['name']
            if len(name) > 45: name = name[:42] + "..."
            
            c.drawString(x_positions[0] + 0.2*cm, y - 0.45*cm, name)
            c.drawRightString(x_positions[1] + 1.8*cm, y - 0.45*cm, str(int(item['qty'])))
            c.drawRightString(x_positions[2] + 2.8*cm, y - 0.45*cm, f"{item['price']:.2f}")
            c.drawRightString(x_positions[3] + 2.8*cm, y - 0.45*cm, f"{(item['qty']*item['price']):.2f}")
            
            c.setStrokeColor(colors.lightgrey)
            c.line(2*cm, y - 0.6*cm, width - 2*cm, y - 0.6*cm)
            y -= 0.6*cm
            
            if y < 3*cm:
                c.showPage()
                y = height - 2*cm

        y -= 0.5*cm
        c.setFillColor(primary_color)
        c.rect(13*cm, y - 1*cm, 6*cm, 1*cm, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 14)
        c.drawRightString(width - 2.2*cm, y - 0.7*cm, f"TOTAL: S/. {total:.2f}")

        c.setFillColor(colors.grey)
        c.setFont("Helvetica", 8)
        c.drawCentredString(width/2, 1*cm, f"Ref: {ref_code} | Generado por Clínica Ramazinni")
        c.save()
        return filename

    # Excel y Word quedan igual por ahora (se pueden adaptar igual pasando ref_code si quieres)
    def generate_excel(self, patient_name, items, total, filename):
        data = []
        for i in items:
            data.append({"Servicio": i['name'], "Cantidad": i['qty'], "Precio": i['price'], "Total": i['qty']*i['price']})
        df = pd.DataFrame(data)
        df.loc[len(df)] = ["TOTAL", "", "", total]
        df.to_excel(filename, index=False)
    
    def generate_word(self, patient_name, items, total, filename):
        pass # Similar structure