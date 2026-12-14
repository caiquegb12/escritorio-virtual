# sync.py — Escritório Virtual -> Caixa de saída
# ---------------------------------------------------------------
# O QUE ESTE PROGRAMA FAZ:
#   Lê tarefas do arquivo tasks.json, que fica NA MESMA PASTA dele,
#   e envia cada tarefa nova para a caixa de saída na nuvem, por
#   HTTPS (só saída). Apaga tarefas Entregues com mais de 30 dias.
#
# O QUE ESTE PROGRAMA NUNCA FAZ:
#   - Não abre nenhuma porta para a internet (nenhum inbound).
#   - Não lê nem escreve nenhuma pasta fora da pasta dele.
#   - Não acessa banco de dados nem nenhum sistema do Mercado Central.
#   - Não envia senha, CPF, dado pessoal ou dado do Mercado.
#   - Só envia estes campos: id, texto (máx. 500 letras), agente,
#     status (Pendente / Fazendo / Entregue), criada_em, atualizada_em.
#
# COMO USAR:
#   1. O TI revisa este código ANTES de instalar. Nada liga sem revisão.
#   2. Preencher config.json (ver o arquivo config.json da pasta).
#   3. Testar à mão:  python sync.py
#   4. Agendar no Agendador de Tarefas do Windows, a cada 5 minutos.
#      Ver LEIA-ME-INSTALACAO.md para o passo a passo.
#
# Requer: Python 3 + biblioteca "requests" (pip install requests).
# Só biblioteca padrão do Python + requests. Nada mais.

import json
import os
import time
import logging
from datetime import datetime, timedelta

try:
    import requests
except ImportError:  # se não houver requests, o programa avisa e não envia
    requests = None

# A pasta do programa é a pasta onde está este arquivo. Nada fora dela.
PASTA = os.path.dirname(os.path.abspath(__file__))
ARQ_TAREFAS = os.path.join(PASTA, "tasks.json")
ARQ_CONFIG = os.path.join(PASTA, "config.json")
ARQ_LOG = os.path.join(PASTA, "sync.log")

logging.basicConfig(
    filename=ARQ_LOG,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

# Só estes campos saem do servidor. Qualquer campo a mais é descartado.
CAMPOS_PERMITIDOS = {"id", "texto", "agente", "status", "criada_em", "atualizada_em"}
STATUS_VALIDOS = {"Pendente", "Fazendo", "Entregue"}


def carregar_config():
    """Lê url e token do config.json (criado na segunda, dentro do servidor)."""
    with open(ARQ_CONFIG, "r", encoding="utf-8") as f:
        cfg = json.load(f)
    url = cfg["url_caixa_saida"]
    token = cfg["token"]
    # Se ainda estiver o placeholder, não inventar nada: parar e avisar no log.
    if url.startswith("<") or token.startswith("<"):
        raise ValueError(
            "config.json ainda está com placeholders. "
            "Preencher url_caixa_saida e token na segunda, dentro do servidor."
        )
    return url, token


def carregar_tarefas():
    if not os.path.exists(ARQ_TAREFAS):
        return []
    with open(ARQ_TAREFAS, "r", encoding="utf-8") as f:
        dados = json.load(f)
    # Aceita lista direta, ou {"tarefas": [...]}.
    if isinstance(dados, dict):
        return dados.get("tarefas", [])
    return dados


def salvar_tarefas(tarefas):
    with open(ARQ_TAREFAS, "w", encoding="utf-8") as f:
        json.dump(tarefas, f, ensure_ascii=False, indent=2)


def limpar_tarefa(t):
    """Só deixa passar os campos permitidos; corta texto e agente."""
    limpa = {k: t[k] for k in CAMPOS_PERMITIDOS if k in t}
    if limpa.get("status") not in STATUS_VALIDOS:
        limpa["status"] = "Pendente"
    limpa["texto"] = str(limpa.get("texto", ""))[:500]
    limpa["agente"] = str(limpa.get("agente", ""))[:80]
    return limpa


def enviar_para_caixa(url, token, tarefa):
    """POST HTTPS de saída, com token no cabeçalho. 3 tentativas."""
    if requests is None:
        logging.error("Biblioteca 'requests' não instalada. Rode: pip install requests")
        return False
    for tentativa in (1, 2, 3):
        try:
            r = requests.post(
                url,
                json=tarefa,
                headers={
                    "Authorization": "Bearer " + token,
                    "Content-Type": "application/json",
                },
                timeout=15,
            )
            if r.status_code in (200, 201):
                logging.info("Enviada tarefa %s (%s)", tarefa.get("id"), tarefa.get("agente"))
                return True
            logging.warning("Tentativa %s: caixa respondeu %s", tentativa, r.status_code)
        except Exception as e:  # sem internet, caixa fora do ar, etc.
            logging.warning("Tentativa %s falhou: %s", tentativa, e)
        time.sleep(5 * tentativa)
    logging.error("Não consegui enviar tarefa %s após 3 tentativas", tarefa.get("id"))
    return False


def limpeza_30_dias(tarefas):
    """Apaga tarefas Entregues com mais de 30 dias. O resto fica."""
    limite = datetime.now() - timedelta(days=30)
    antes = len(tarefas)
    mantidas = []
    for t in tarefas:
        try:
            data = datetime.fromisoformat(str(t.get("atualizada_em", "")))
        except ValueError:
            data = datetime.now()  # sem data válida, não apaga
        if t.get("status") == "Entregue" and data < limite:
            continue  # apaga
        mantidas.append(t)
    if len(mantidas) != antes:
        logging.info("Limpeza: apagadas %s tarefas com +30 dias", antes - len(mantidas))
    return mantidas


def main():
    url, token = carregar_config()
    tarefas = carregar_tarefas()
    tarefas = limpeza_30_dias(tarefas)
    # "enviada" é só controle interno, dentro do arquivo: nunca sai do servidor.
    for t in tarefas:
        if not t.get("enviada"):
            if enviar_para_caixa(url, token, limpar_tarefa(t)):
                t["enviada"] = True
    salvar_tarefas(tarefas)
    logging.info("Sync terminado. %s tarefas no arquivo.", len(tarefas))


if __name__ == "__main__":
    main()
