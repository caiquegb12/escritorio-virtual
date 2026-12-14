# receber.py — Recebedor interno do Escritório Virtual
# ---------------------------------------------------------------
# O QUE ESTE PROGRAMA FAZ:
#   Fica escutando SÓ dentro da rede interna do Mercado e recebe as
#   tarefas que o Escritório Virtual manda, gravando em tasks.json
#   (a mesma pasta dele). O sync.py depois envia essas tarefas para
#   fora, pela caixa de saída. Sem este programa, o escritório não
#   consegue entregar nenhuma tarefa no servidor — o sync.py sozinho
#   só lê o arquivo, não recebe nada.
#
# O QUE ESTE PROGRAMA NUNCA FAZ:
#   - Não abre nada para a internet. Escuta só no endereço interno
#     configurado (por padrão, só no próprio servidor: 127.0.0.1).
#   - Não lê nem escreve nenhuma pasta fora da pasta dele.
#   - Não acessa banco de dados nem nenhum sistema do Mercado Central.
#   - Não pede nem aceita token/senha: a proteção dele é só estar
#     dentro da rede interna. O token do config.json protege SÓ a
#     caixa de saída na nuvem (sync.py) e NUNCA vai para a página
#     do escritório — a página é pública, então nenhum segredo pode
#     morar nela. Quem estiver fora da rede interna não alcança
#     este programa de jeito nenhum.
#   - Só aceita estes campos: id, texto (máx. 500 letras), agente,
#     status (Pendente / Fazendo / Entregue), criada_em, atualizada_em.
#
# COMO USAR:
#   1. O TI revisa este código ANTES de instalar. Nada liga sem revisão.
#   2. Preencher config.json (mesmo token do sync.py).
#   3. Testar à mão:  python receber.py
#      Depois, num outro terminal: mandar uma tarefa de teste
#      (ver LEIA-ME-INSTALACAO.md, Passo 5b).
#   4. Deixar rodando junto com o sync.py (Agendador de Tarefas,
#      na inicialização do servidor, ou enquanto o escritório
#      estiver em uso no trabalho).
#
# Requer: só a biblioteca padrão do Python. Nada mais.

import json
import os
import logging
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

# A pasta do programa é a pasta onde está este arquivo. Nada fora dela.
PASTA = os.path.dirname(os.path.abspath(__file__))
ARQ_TAREFAS = os.path.join(PASTA, "tasks.json")
ARQ_CONFIG = os.path.join(PASTA, "config.json")
ARQ_LOG = os.path.join(PASTA, "receber.log")

logging.basicConfig(
    filename=ARQ_LOG,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

CAMPOS_PERMITIDOS = {"id", "texto", "agente", "status", "criada_em", "atualizada_em"}
STATUS_VALIDOS = {"Pendente", "Fazendo", "Entregue"}


def carregar_config():
    """Lê o endereço interno do config.json (criado na segunda).

    O token do config.json NÃO é usado aqui: ele protege só a caixa
    de saída na nuvem (sync.py) e nunca pode ir para a página do
    escritório, que é pública. A proteção deste programa é estar
    escutando só dentro da rede interna.
    """
    with open(ARQ_CONFIG, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    # Por padrão escuta só no próprio servidor. O TI pode trocar para o
    # endereço interno do servidor se o escritório rodar em outro PC
    # da mesma rede interna — nunca um endereço da internet.
    endereco = cfg.get("endereco_interno", "127.0.0.1")
    porta = int(cfg.get("porta_interna", 8765))
    return endereco, porta


def carregar_tarefas():
    if not os.path.exists(ARQ_TAREFAS):
        return {"tarefas": []}
    with open(ARQ_TAREFAS, "r", encoding="utf-8") as f:
        dados = json.load(f)
    if isinstance(dados, dict):
        return dados
    return {"tarefas": dados}


def salvar_tarefas(dados):
    with open(ARQ_TAREFAS, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)


def limpar_tarefa(t):
    """Só deixa passar os campos permitidos; corta texto e agente."""
    limpa = {k: t[k] for k in CAMPOS_PERMITIDOS if k in t}
    if limpa.get("status") not in STATUS_VALIDOS:
        limpa["status"] = "Pendente"
    limpa["texto"] = str(limpa.get("texto", ""))[:500]
    limpa["agente"] = str(limpa.get("agente", ""))[:80]
    if "id" not in limpa or not str(limpa["id"]).strip():
        limpa["id"] = "tarefa-" + datetime.now().strftime("%Y%m%d-%H%M%S")
    agora = datetime.now().isoformat(timespec="seconds")
    limpa.setdefault("criada_em", agora)
    limpa["atualizada_em"] = agora
    return limpa


class Recebedor(BaseHTTPRequestHandler):
    # Não mostrar versão do servidor nas respostas.
    server_version = "EscritorioRecebedor"
    sys_version = ""

    def log_message(self, *args):
        pass  # o log é o arquivo receber.log, não a tela

    def _responder(self, codigo, mensagem):
        corpo = json.dumps({"ok": codigo == 200, "mensagem": mensagem}).encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_POST(self):
        # Só existe um caminho: /escritorio/tarefas. O resto é 404.
        if self.path != "/escritorio/tarefas":
            self._responder(404, "Caminho desconhecido.")
            return
        # Sem token aqui de propósito: a página do escritório é pública
        # e nenhum segredo pode morar nela. A proteção é o programa
        # escutar só dentro da rede interna. O IP de quem enviou fica
        # no log, para o TI conferir.
        logging.info("Recebimento de %s", self.client_address[0])
        try:
            tamanho = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            tamanho = 0
        if tamanho <= 0 or tamanho > 4096:
            self._responder(400, "Tarefa vazia ou grande demais.")
            return
        try:
            tarefa = json.loads(self.rfile.read(tamanho).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            self._responder(400, "Tarefa não é um JSON válido.")
            return
        if not isinstance(tarefa, dict):
            self._responder(400, "Tarefa inválida.")
            return
        tarefa = limpar_tarefa(tarefa)
        dados = carregar_tarefas()
        lista = dados.get("tarefas", [])
        # Se a tarefa já existe (mesmo id), só atualiza o status/texto.
        for existente in lista:
            if existente.get("id") == tarefa["id"]:
                existente.update(tarefa)
                break
        else:
            lista.append(tarefa)
        dados["tarefas"] = lista
        salvar_tarefas(dados)
        logging.info(
            "Recebida tarefa %s (%s) status %s",
            tarefa.get("id"),
            tarefa.get("agente"),
            tarefa.get("status"),
        )
        self._responder(200, "Tarefa recebida.")

    def do_GET(self):
        # Sem página, sem lista de tarefas pela rede. Só um "estou vivo".
        if self.path == "/escritorio/saude":
            self._responder(200, "Recebedor ligado.")
            return
        self._responder(404, "Caminho desconhecido.")


if __name__ == "__main__":
    ENDERECO, PORTA = carregar_config()
    servidor = HTTPServer((ENDERECO, PORTA), Recebedor)
    logging.info("Recebedor ligado em %s:%s (só rede interna).", ENDERECO, PORTA)
    print("Recebedor ligado em %s:%s — só rede interna, nada na internet." % (ENDERECO, PORTA))
    print("Para parar: Ctrl+C. O sync.py continua mandando o que já foi recebido.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        servidor.shutdown()
