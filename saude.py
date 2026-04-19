import customtkinter as ctk
from tkinter import filedialog, messagebox
import pdfplumber
import re
from fpdf import FPDF
from collections import defaultdict
import os

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

class SaudePlusApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Saúde Plus - Data Cleansing V6 (Raio-X)")
        self.geometry("550x700") # Aumentei um pouco a altura para caber o novo botão
        self.resizable(False, False)

        self.equipe_ativa = ["MARIA DE LOURDES", "VINICIUS", "DANIELA", "TIAGO", "ANDREIA"]

        self.lbl_titulo = ctk.CTkLabel(self, text="Gestão de Cadastros e Triagem", font=ctk.CTkFont(size=22, weight="bold"))
        self.lbl_titulo.pack(pady=(20, 5))
        self.lbl_sub = ctk.CTkLabel(self, text="Ferramentas avançadas de higienização de base", font=ctk.CTkFont(size=14))
        self.lbl_sub.pack(pady=(0, 20))

        self.frame = ctk.CTkFrame(self)
        self.frame.pack(pady=10, padx=30, fill="both", expand=True)
        
        ctk.CTkLabel(self.frame, text="Análises de Conformidade de CPF:", font=ctk.CTkFont(weight="bold")).pack(pady=(15, 5))

        self.btn_vazio = ctk.CTkButton(self.frame, text="Gerar PDF: CPFs AUSENTES", fg_color="#34495e", hover_color="#2c3e50", command=lambda: self.executar_filtro("vazio"))
        self.btn_vazio.pack(pady=5, padx=40, fill="x")

        self.btn_invalido = ctk.CTkButton(self.frame, text="Gerar PDF: CPFs INVÁLIDOS (Erros)", fg_color="#e67e22", hover_color="#d35400", command=lambda: self.executar_filtro("invalido"))
        self.btn_invalido.pack(pady=5, padx=40, fill="x")

        ctk.CTkLabel(self.frame, text="Análises de Banco de Dados:", font=ctk.CTkFont(weight="bold")).pack(pady=(20, 5))

        self.btn_antigos = ctk.CTkButton(self.frame, text="Gerar PDF: Cadastros em ACS ANTIGOS", fg_color="#8e44ad", hover_color="#732d91", command=lambda: self.executar_filtro("acs_antigo"))
        self.btn_antigos.pack(pady=5, padx=40, fill="x")

        self.btn_duplicados = ctk.CTkButton(self.frame, text="Gerar PDF: Cadastros DUPLICADOS", fg_color="#c0392b", hover_color="#962d22", command=lambda: self.executar_filtro("duplicado"))
        self.btn_duplicados.pack(pady=5, padx=40, fill="x")

        # --- NOVO BOTÃO DE AUDITORIA ---
        self.btn_auditoria = ctk.CTkButton(self.frame, text="Gerar TXT: Auditoria de Leitura (RAIO-X)", fg_color="#7f8c8d", hover_color="#95a5a6", command=lambda: self.executar_filtro("auditoria"))
        self.btn_auditoria.pack(pady=(20, 5), padx=40, fill="x")

        self.lbl_status = ctk.CTkLabel(self, text="Aguardando arquivo...", text_color="gray")
        self.lbl_status.pack(pady=15)

    def validar_cpf(self, cpf):
        cpf = re.sub(r'\D', '', str(cpf))
        if len(cpf) != 11 or cpf == cpf[0] * 11: return False
        
        soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
        digito_1 = (soma * 10) % 11
        if digito_1 == 10: digito_1 = 0
        if digito_1 != int(cpf[9]): return False

        soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
        digito_2 = (soma * 10) % 11
        if digito_2 == 10: digito_2 = 0
        if digito_2 != int(cpf[10]): return False

        return True

    def executar_filtro(self, tipo):
        caminho_entrada = filedialog.askopenfilename(title="Selecione o Relatório do Sistema", filetypes=[("PDF", "*.pdf")])
        if not caminho_entrada: return

        self.lbl_status.configure(text="Varrendo banco de dados... Aguarde.", text_color="white")
        self.update()

        try:
            resultados = []
            todos_pacientes = []
            acs_atual = "DESCONHECIDO"
            is_acs_ativo = True

            with pdfplumber.open(caminho_entrada) as pdf:
                for pagina in pdf.pages:
                    tabela = pagina.extract_table()
                    if not tabela: continue
                    
                    for linha in tabela:
                        if not linha or not linha[0]: continue
                        
                        bloco_texto_cru = linha[0]
                        bloco_linha_unica = bloco_texto_cru.replace('\n', ' ')
                        
                        if "PROFISISONAL:" in bloco_linha_unica.upper() or "PROFISSIONAL:" in bloco_linha_unica.upper():
                            partes = bloco_linha_unica.upper().split(":", 1)[1].strip()
                            acs_atual = re.sub(r'^\d+\s+', '', partes)
                            is_acs_ativo = any(membro in acs_atual for membro in self.equipe_ativa)
                            continue

                        if "Paci-CPF-CNS" in bloco_texto_cru or not bloco_texto_cru.strip(): continue
                        
                        nome = bloco_linha_unica.split('-')[0].strip()
                        if not nome or "Exercício:" in nome or "Total Profissional" in nome or "Quantidade" in nome: continue
                        
                        # --- EXTRAÇÃO ABSOLUTA (Ignora se tem ponto, espaço ou traço no meio do numero) ---
                        # Busca exatamente 11 digitos cercados por letras/vazios
                        match_cpf = re.search(r'(?<!\d)(?:\d[\.\-\s]*){11}(?!\d)', bloco_linha_unica)
                        cpf_limpo = re.sub(r'\D', '', match_cpf.group()) if match_cpf else None
                        
                        # Busca exatamente 15 digitos
                        match_cns = re.search(r'(?<!\d)(?:\d[\.\-\s]*){15}(?!\d)', bloco_linha_unica)
                        cns_limpo = re.sub(r'\D', '', match_cns.group()) if match_cns else None
                        # --------------------------------------------------------------------------------

                        todos_pacientes.append({
                            "nome": nome, "cpf": cpf_limpo, "cns": cns_limpo, "acs": acs_atual
                        })

                        if tipo == "vazio" and not cpf_limpo:
                            resultados.append(f"{nome} (Resp: {acs_atual})")
                        
                        elif tipo == "invalido" and cpf_limpo and not self.validar_cpf(cpf_limpo):
                            resultados.append(f"{nome} - CPF: {cpf_limpo} (Resp: {acs_atual})")
                            
                        elif tipo == "acs_antigo" and not is_acs_ativo:
                            resultados.append(f"{nome} -> Vinculado a: {acs_atual}")
                            
                        elif tipo == "auditoria":
                            status = "VÁLIDO" if cpf_limpo and self.validar_cpf(cpf_limpo) else "INVÁLIDO ou VAZIO"
                            resultados.append(f"NOME: {nome} | CPF LIDO: {cpf_limpo or 'Nenhum'} | STATUS: {status}")

            # GERAÇÃO DO ARQUIVO TXT DE AUDITORIA
            if tipo == "auditoria":
                with open("AUDITORIA_SISTEMA.txt", "w", encoding="utf-8") as txt_file:
                    txt_file.write("=== RAIO-X DE LEITURA DO PDF ===\nUse Ctrl+F para buscar o seu paciente de teste.\n\n")
                    for r in resultados:
                        txt_file.write(r + "\n")
                
                self.lbl_status.configure(text=f"Auditoria concluída com sucesso.", text_color="#27ae60")
                messagebox.showinfo("Sucesso", "O arquivo 'AUDITORIA_SISTEMA.txt' foi gerado. Abra-o para verificar a leitura!")
                return

            # GERAÇÃO DOS PDFs NORMAIS
            if tipo == "duplicado":
                resultados = self.encontrar_duplicados(todos_pacientes)
                titulo_relatorio, arquivo_saida = "Alerta de Multiplicidade (Cadastros Duplicados)", "LISTA_DUPLICADOS.pdf"
            elif tipo == "vazio":
                titulo_relatorio, arquivo_saida = "Pacientes sem CPF no Sistema", "LISTA_SEM_CPF.pdf"
            elif tipo == "invalido":
                titulo_relatorio, arquivo_saida = "Pacientes com Erro no CPF (Matematica)", "LISTA_CPF_INVALIDO.pdf"
            elif tipo == "acs_antigo":
                titulo_relatorio, arquivo_saida = "Cadastros em Microareas Inativas (ACS Antigos)", "LISTA_ACS_ANTIGOS.pdf"

            self.gerar_pdf_final(resultados, titulo_relatorio, arquivo_saida)
            
            self.lbl_status.configure(text=f"Concluído! Relatório gerado com sucesso.", text_color="#27ae60")
            messagebox.showinfo("Sucesso", f"O PDF '{arquivo_saida}' foi gerado na pasta do programa!")

        except Exception as e:
            self.lbl_status.configure(text="Erro ao processar arquivo.", text_color="#e74c3c")
            messagebox.showerror("Erro Crítico", f"Detalhes: {str(e)}")

    def encontrar_duplicados(self, lista_pacientes):
        mapa_cpf = defaultdict(list)
        mapa_cns = defaultdict(list)
        mapa_nome = defaultdict(list)

        for p in lista_pacientes:
            mapa_nome[p['nome']].append(p)
            if p['cpf']: mapa_cpf[p['cpf']].append(p)
            if p['cns']: mapa_cns[p['cns']].append(p)

        relatorio_duplicados = []

        relatorio_duplicados.append("==== DUPLICIDADE POR CPF ====")
        for cpf, pacientes in mapa_cpf.items():
            if len(pacientes) > 1:
                relatorio_duplicados.append(f"CPF {cpf} usado {len(pacientes)} vezes:")
                for p in pacientes:
                    relatorio_duplicados.append(f"  -> {p['nome']} (Resp: {p['acs']})")

        relatorio_duplicados.append(" ")
        relatorio_duplicados.append("==== DUPLICIDADE POR CNS ====")
        for cns, pacientes in mapa_cns.items():
            if len(pacientes) > 1:
                relatorio_duplicados.append(f"CNS {cns} usado {len(pacientes)} vezes:")
                for p in pacientes:
                    relatorio_duplicados.append(f"  -> {p['nome']} (Resp: {p['acs']})")

        relatorio_duplicados.append(" ")
        relatorio_duplicados.append("==== POSSIVEIS HOMONIMOS (Nomes Repetidos) ====")
        for nome, pacientes in mapa_nome.items():
            if len(pacientes) > 1:
                relatorio_duplicados.append(f"Nome '{nome}' aparece {len(pacientes)} vezes:")
                for p in pacientes:
                    cpf_txt = p['cpf'] if p['cpf'] else "Sem CPF"
                    relatorio_duplicados.append(f"  -> CPF: {cpf_txt} (Resp: {p['acs']})")

        return relatorio_duplicados

    def gerar_pdf_final(self, dados, titulo, nome_arquivo):
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 10, titulo.encode('latin-1', 'replace').decode('latin-1'), new_x="LMARGIN", new_y="NEXT", align='C')
        pdf.ln(5)
        
        pdf.set_font("Helvetica", size=10)
        contador = 0
        
        if not dados or (len(dados) == 3 and "====" in dados[0]): 
            pdf.set_text_color(20, 120, 20)
            pdf.cell(0, 10, "Nenhuma pendência encontrada.", new_x="LMARGIN", new_y="NEXT")
        else:
            for item in dados:
                linha = str(item).encode('latin-1', 'replace').decode('latin-1')
                
                # Reseta contador em novas secções de duplicidade
                if linha.startswith("===="):
                    contador = 0
                    pdf.ln(3)
                    pdf.set_font("Helvetica", "B", 11)
                    pdf.cell(0, 8, linha, new_x="LMARGIN", new_y="NEXT")
                    pdf.set_font("Helvetica", size=10)
                    continue

                if linha.strip() == "":
                    pdf.ln(2)
                    continue

                # Se for um item principal (não recuado), enumera
                if not linha.startswith("  ->"):
                    contador += 1
                    texto_final = f"{contador}. {linha}"
                    pdf.cell(0, 8, texto_final, new_x="LMARGIN", new_y="NEXT")
                    # Desenha linha separadora para facilitar a leitura visual
                    if "Resp:" in linha:
                        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
                else:
                    # Itens secundários (detalhes de duplicidade)
                    pdf.set_font("Helvetica", "I", 9)
                    pdf.cell(10)
                    pdf.cell(0, 7, linha, new_x="LMARGIN", new_y="NEXT")
                    pdf.set_font("Helvetica", size=10)

        pdf.output(nome_arquivo)

if __name__ == "__main__":
    app = SaudePlusApp()
    app.mainloop()