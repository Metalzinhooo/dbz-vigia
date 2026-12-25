# -*- coding: utf-8 -*-
"""Vigia de fora (roda no GitHub, sem o PC): se o servidor do jogo nao responde, posta um alerta vermelho no
#status-do-jogo por um webhook; quando volta, o mesmo alerta vira "voltou". ALVO e WEBHOOK vem dos segredos."""
import json
import os
import time
import urllib.error
import urllib.request

GUARDA = "alerta.json"
ESPERA = float(os.environ.get("ESPERA", "30"))
AGENTE = "DiscordBot (dbz-vigia, 1.0)"


def no_ar(alvo):
    try:
        p = urllib.request.Request(alvo, headers={"ngrok-skip-browser-warning": "1", "User-Agent": "DBZ-estado"})
        with urllib.request.urlopen(p, timeout=20) as r:
            return r.status == 200 and b"servidor de salas" in r.read(200)
    except Exception:
        return False


def confere(alvo):
    """So diz que caiu depois de 3 falhas seguidas."""
    for i in range(3):
        if no_ar(alvo):
            return True
        if i < 2:
            time.sleep(ESPERA)
    return False


def manda(url, metodo, titulo, texto, cor):
    dados = {"username": "Radar Z", "allowed_mentions": {"parse": []},
             "embeds": [{"description": "## %s\n%s" % (titulo, texto), "color": cor}]}
    if metodo == "PATCH":
        del dados["username"]
    p = urllib.request.Request(url, data=json.dumps(dados).encode("utf-8"), method=metodo,
                               headers={"Content-Type": "application/json", "User-Agent": AGENTE})
    with urllib.request.urlopen(p, timeout=30) as r:
        return json.loads(r.read() or b"{}")


def passo(alvo, webhook, agora=None):
    agora = int(agora or time.time())
    try:
        with open(GUARDA, encoding="utf-8") as f:
            caido = json.load(f)
    except (OSError, ValueError):
        caido = {}
    online = confere(alvo)
    if not online and not caido:
        r = manda(webhook + "?wait=true", "POST", "\U0001F534 Servidor fora do ar",
                  "**O online est\u00e1 indispon\u00edvel agora.** O modo offline continua normal.\n"
                  "Fora desde <t:%d:R>." % agora, 0xE74C3C)
        caido = {"msg": r["id"], "desde": agora}
    elif online and caido:
        try:
            manda("%s/messages/%s" % (webhook, caido["msg"]), "PATCH", "\U0001F7E2 O servidor voltou!",
                  "Ficou fora de <t:%d:t> at\u00e9 <t:%d:t>." % (caido["desde"], agora), 0x2ECC71)
        except urllib.error.HTTPError as e:
            if e.code != 404:           # 404 = apagaram o alerta: so esquece
                raise
        caido = {}
    with open(GUARDA, "w", encoding="utf-8") as f:
        json.dump(caido, f)


if __name__ == "__main__":
    passo(os.environ["ALVO"], os.environ["WEBHOOK"])
