import customtkinter as ctk
from tkinter import filedialog
import pdfplumber

# Inicia janela invisível só para abrir o selecionador de arquivo
root = ctk.CTk()
root.withdraw()

caminho = filedialog.askopenfilename(title="Selecione o PDF para Debug", filetypes=[("PDF", ".pdf")])

if caminho:
    with pdfplumber.open(caminho) as pdf:
        pagina = pdf.pages[0] # Pega só a primeira página para não travar
        
        print("\n============= COMO O PYTHON VÊ A TABELA =============")
        tabela = pagina.extract_table()
        if tabela:
            # Imprime apenas as 8 primeiras linhas para não poluir
            for i, linha in enumerate(tabela[:8]): 
                print(f"Linha {i}: {repr(linha)}")
        else:
            print("Nenhuma tabela perfeitamente desenhada detectada pelo pdfplumber.")

        print("\n============= COMO O PYTHON VÊ O TEXTO PURO =============")
        texto = pagina.extract_text()
        if texto:
            print(repr(texto[:1500])) # Imprime os primeiros 1500 caracteres
        else:
            print("Nenhum texto detectado.")
else:
    print("Nenhum arquivo selecionado.")