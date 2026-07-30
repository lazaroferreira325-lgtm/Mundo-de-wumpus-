import tkinter as tk
from tkinter import ttk
import random
import time
import math
from collections import deque

# ============================================================
#  UTILITÁRIOS
# ============================================================

DIRECOES = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def dist_manhattan(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


# ============================================================
#  ETAPA 7 - AMBIENTE MULTIAGENTE (Dilema do Prisioneiro)
# ============================================================

class DilemaPrisioneiro:
    """Ambiente de Interação Social entre o Agente e o Wumpus,
    construído a partir do Jogo Dilema do Prisioneiro."""

    def __init__(self, T=5, R=3, P=1, S=0, disputas=3, rodadas=5):
        self.T, self.R, self.P, self.S = T, R, P, S
        self.disputas = disputas
        self.rodadas = rodadas

    def payoff(self, a, b):
        if a == 'C' and b == 'C':
            return (self.R, self.R)
        if a == 'C' and b == 'D':
            return (self.S, self.T)
        if a == 'D' and b == 'C':
            return (self.T, self.S)
        return (self.P, self.P)

    def escolha(self, estrategia):
        if estrategia == 'sempre_coopera':
            return 'C'
        if estrategia == 'sempre_desiste':
            return 'D'
        return random.choice(['C', 'D'])

    def jogar_disputa(self, estrat_agente, estrat_wumpus):
        total_a = total_w = 0
        for _ in range(self.rodadas):
            a = self.escolha(estrat_agente)
            w = self.escolha(estrat_wumpus)
            pa, pw = self.payoff(a, w)
            total_a += pa
            total_w += pw
        return total_a, total_w

    def jogar_torneio(self, estrat_agente='aleatoria', estrat_wumpus='aleatoria'):
        vit_a = vit_w = empates = 0
        resultado_disputas = []
        for _ in range(self.disputas):
            ta, tw = self.jogar_disputa(estrat_agente, estrat_wumpus)
            if ta > tw:
                vit_a += 1
            elif tw > ta:
                vit_w += 1
            else:
                empates += 1
            resultado_disputas.append((ta, tw))
        if vit_a > vit_w:
            vencedor = 'Agente'
        elif vit_w > vit_a:
            vencedor = 'Wumpus'
        else:
            vencedor = 'Empate'
        return vencedor, vit_a, vit_w, empates, resultado_disputas


# ============================================================
#  ETAPA 6 - WUMPUS COMO AGENTE (3 versões)
# ============================================================

class WumpusAgente:
    """O Wumpus age como agente, tentando impedir que o Agente pegue o
    ouro e retorne à casa (0,0). Sente o cheiro do Agente quando ele
    está adjacente e "ouve o grito" quando o captura."""

    def __init__(self, versao=1, tamanho=6):
        self.versao = versao
        self.tamanho = tamanho
        self.pos = [0, 0]
        self.vivo = True

        self.estado = 'PATRULHA'
        self.alvo_memoria = None
        self.turnos_sem_sentir = 0

        self.q_table = {}
        self.alpha, self.gamma, self.epsilon = 0.3, 0.8, 0.2
        self.ultimo_estado = None
        self.ultima_acao = None
        self.capturas = 0
        self.episodios = 0

    def posicionar(self, pos):
        self.pos = list(pos)

    def sente_agente(self, agente_pos):
        return dist_manhattan(self.pos, agente_pos) == 1

    def _mover_em_direcao(self, alvo):
        dx, dy = alvo[0] - self.pos[0], alvo[1] - self.pos[1]
        movs = []
        if dx > 0: movs.append((1, 0))
        if dx < 0: movs.append((-1, 0))
        if dy > 0: movs.append((0, 1))
        if dy < 0: movs.append((0, -1))
        return random.choice(movs) if movs else random.choice(DIRECOES)

    def _mover_aleatorio(self):
        return random.choice(DIRECOES)

    def _aplicar(self, mov):
        nx, ny = self.pos[0] + mov[0], self.pos[1] + mov[1]
        if 0 <= nx < self.tamanho and 0 <= ny < self.tamanho:
            self.pos = [nx, ny]

    def decidir(self, agente_pos):
        if not self.vivo:
            return
        if self.versao == 1:
            self._v1_reativo_simples(agente_pos)
        elif self.versao == 2:
            self._v2_reativo_estado(agente_pos)
        else:
            self._v3_aprendizagem(agente_pos)

    def _v1_reativo_simples(self, agente_pos):
        mov = self._mover_em_direcao(agente_pos) if self.sente_agente(agente_pos) else self._mover_aleatorio()
        self._aplicar(mov)

    def _v2_reativo_estado(self, agente_pos):
        if self.sente_agente(agente_pos):
            self.estado = 'CACA'
            self.alvo_memoria = list(agente_pos)
            self.turnos_sem_sentir = 0
        elif self.estado == 'CACA':
            self.turnos_sem_sentir += 1
            if self.turnos_sem_sentir > 3:
                self.estado = 'PATRULHA'
                self.alvo_memoria = None

        mov = self._mover_em_direcao(self.alvo_memoria) if (self.estado == 'CACA' and self.alvo_memoria) \
            else self._mover_aleatorio()
        self._aplicar(mov)

    def _estado_relativo(self, agente_pos):
        dx = max(-1, min(1, agente_pos[0] - self.pos[0]))
        dy = max(-1, min(1, agente_pos[1] - self.pos[1]))
        return (dx, dy)

    def _v3_aprendizagem(self, agente_pos):
        estado = self._estado_relativo(agente_pos)
        if estado not in self.q_table:
            self.q_table[estado] = {a: 0.0 for a in DIRECOES}

        if self.ultimo_estado is not None:
            # recompensa contínua: quanto mais perto do Agente, melhor (não só quando adjacente)
            if self.sente_agente(agente_pos):
                recompensa = 5
            else:
                recompensa = -0.1 * dist_manhattan(self.pos, agente_pos)
            max_q = max(self.q_table[estado].values())
            antigo = self.q_table[self.ultimo_estado][self.ultima_acao]
            self.q_table[self.ultimo_estado][self.ultima_acao] = antigo + self.alpha * (
                recompensa + self.gamma * max_q - antigo)

        # epsilon decresce conforme o Wumpus acumula experiência (menos exploração, mais "sabedoria")
        epsilon_atual = max(0.05, self.epsilon - 0.0015 * self.episodios)
        if random.random() < epsilon_atual:
            acao = random.choice(DIRECOES)
        else:
            melhor_valor = max(self.q_table[estado].values())
            melhores = [a for a, v in self.q_table[estado].items() if v == melhor_valor]
            acao = random.choice(melhores)  # desempate aleatório em vez de sempre a primeira direção

        self.ultimo_estado, self.ultima_acao = estado, acao
        self._aplicar(acao)

    def recompensar_captura(self):
        self.capturas += 1
        if self.versao == 3 and self.ultimo_estado is not None:
            antigo = self.q_table[self.ultimo_estado][self.ultima_acao]
            self.q_table[self.ultimo_estado][self.ultima_acao] = antigo + self.alpha * (50 - antigo)


# ============================================================
#  AGENTE INTELIGENTE (memória + BFS)
# ============================================================

class AgenteInteligente:
    def __init__(self, tamanho):
        self.tamanho = tamanho
        self.memoria = [["?" for _ in range(tamanho)] for _ in range(tamanho)]
        self.pos = [0, 0]
        self.memoria[0][0] = "seguro"
        self.tem_ouro = False
        self.tem_flecha = True

    def vizinhos(self, x, y):
        v = []
        if x > 0: v.append((x - 1, y))
        if x < self.tamanho - 1: v.append((x + 1, y))
        if y > 0: v.append((x, y - 1))
        if y < self.tamanho - 1: v.append((x, y + 1))
        return v

    def perceber(self, world, wumpus_pos, wumpus_vivo):
        x, y = self.pos
        self.memoria[x][y] = "visitado"
        viz = self.vizinhos(x, y)

        brisa = any(world[vx][vy] == "P" for vx, vy in viz)
        fedor = wumpus_vivo and any((vx, vy) == tuple(wumpus_pos) for vx, vy in viz)

        if not brisa and not fedor:
            for vx, vy in viz:
                if self.memoria[vx][vy] == "?":
                    self.memoria[vx][vy] = "seguro"
        if brisa:
            for vx, vy in viz:
                if self.memoria[vx][vy] == "?":
                    self.memoria[vx][vy] = "suspeito_poco"
        if fedor:
            for vx, vy in viz:
                if self.memoria[vx][vy] == "?":
                    self.memoria[vx][vy] = "suspeito_wumpus"

        eventos = []
        if brisa: eventos.append("Brisa")
        if fedor: eventos.append("Fedor")
        return eventos, fedor

    def bfs(self, inicio, fim):
        fila = deque([[inicio]])
        visit = {inicio}
        while fila:
            caminho = fila.popleft()
            x, y = caminho[-1]
            if (x, y) == fim:
                return caminho[1:]
            for vx, vy in self.vizinhos(x, y):
                if (vx, vy) not in visit and self.memoria[vx][vy] != "suspeito_poco":
                    visit.add((vx, vy))
                    fila.append(caminho + [(vx, vy)])
        return None

    def decidir_movimento(self):
        x, y = self.pos
        if self.tem_ouro:
            caminho = self.bfs((x, y), (0, 0))
            if caminho:
                return list(caminho[0])

        seguros, visitados = [], []
        for vx, vy in self.vizinhos(x, y):
            estado = self.memoria[vx][vy]
            if estado == "seguro": seguros.append((vx, vy))
            if estado == "visitado": visitados.append((vx, vy))

        if seguros:
            return list(random.choice(seguros))
        if visitados:
            return list(random.choice(visitados))
        return list(random.choice(self.vizinhos(x, y)))


# ============================================================
#  MODELO DA SIMULAÇÃO (sem interface -> reaproveitável na validação)
#  passo() devolve uma lista de EVENTOS ESTRUTURADOS (dicts), o que
#  permite à interface animar cada evento em sequência.
# ============================================================

class Simulacao:
    def __init__(self, tamanho, wumpus_versao=1, prioridade='agente', wumpus=None):
        self.tamanho = tamanho
        self.prioridade = prioridade

        self.world = [[" " for _ in range(tamanho)] for _ in range(tamanho)]
        self.agente = AgenteInteligente(tamanho)
        self.ouro_pos = None

        self.pontos = 0
        self.movimentos = 0
        self.mortes_poco = 0
        self.mortes_wumpus = 0
        self.wumpus_morto = False
        self.terminado = False
        self.venceu = False
        self.inicio = time.time()

        self._colocar_ouro()
        self._colocar_pocos()

        if wumpus is not None:
            self.wumpus = wumpus
            self.wumpus.vivo = True
            self.wumpus.tamanho = tamanho
            self.wumpus.episodios += 1
        else:
            self.wumpus = WumpusAgente(versao=wumpus_versao, tamanho=tamanho)
        self._posicionar_wumpus()

    def _colocar_ouro(self):
        while True:
            x, y = random.randrange(self.tamanho), random.randrange(self.tamanho)
            if (x, y) != (0, 0):
                self.world[x][y] = "O"
                self.ouro_pos = (x, y)
                break

    def _colocar_pocos(self):
        for _ in range(random.randint(1, self.tamanho)):
            x, y = random.randrange(self.tamanho), random.randrange(self.tamanho)
            if self.world[x][y] == " " and (x, y) != (0, 0):
                self.world[x][y] = "P"

    def _posicionar_wumpus(self):
        while True:
            x, y = random.randrange(self.tamanho), random.randrange(self.tamanho)
            if self.world[x][y] == " " and (x, y) != (0, 0):
                self.wumpus.posicionar([x, y])
                break

    def passo(self):
        if self.terminado:
            return []
        eventos = []
        ordem = [self.prioridade, 'wumpus' if self.prioridade == 'agente' else 'agente']
        for quem in ordem:
            eventos += self._passo_agente() if quem == 'agente' else self._passo_wumpus()
            if self._verificar_fim():
                eventos.append({'tipo': 'venceu'})
                break
        return eventos

    def _passo_agente(self):
        eventos = []
        x, y = self.agente.pos
        percep, fedor = self.agente.perceber(self.world, self.wumpus.pos,
                                              self.wumpus.vivo and not self.wumpus_morto)
        if 'Brisa' in percep:
            eventos.append({'tipo': 'brisa', 'pos': [x, y]})
        if 'Fedor' in percep:
            eventos.append({'tipo': 'fedor', 'pos': [x, y]})

        if self.world[x][y] == "O" and not self.agente.tem_ouro:
            self.agente.tem_ouro = True
            self.world[x][y] = " "
            self.pontos += 500
            eventos.append({'tipo': 'ouro', 'pos': [x, y]})

        if fedor and self.agente.tem_flecha and not self.wumpus_morto:
            self.agente.tem_flecha = False
            eventos.append({'tipo': 'flecha', 'pos': [x, y]})
            if self.wumpus.vivo and dist_manhattan([x, y], self.wumpus.pos) == 1:
                self.wumpus_morto = True
                self.wumpus.vivo = False
                self.pontos += 300
                eventos.append({'tipo': 'flecha_matou', 'pos': list(self.wumpus.pos)})
            else:
                eventos.append({'tipo': 'flecha_errou'})

        pos_antes = list(self.agente.pos)
        novo = self.agente.decidir_movimento()
        self.agente.pos = novo
        self.movimentos += 1
        self.pontos -= 1
        eventos.append({'tipo': 'mover_agente', 'de': pos_antes, 'para': list(novo)})

        if self.wumpus.vivo and not self.wumpus_morto and self.agente.pos == self.wumpus.pos:
            eventos.append({'tipo': 'captura', 'pos': list(self.agente.pos)})
            self.mortes_wumpus += 1
            self.pontos -= 300
            self.wumpus.recompensar_captura()
            self._resetar_agente()
            eventos.append({'tipo': 'reset_agente', 'para': [0, 0]})
        elif self.world[self.agente.pos[0]][self.agente.pos[1]] == "P":
            eventos.append({'tipo': 'morte_poco', 'pos': list(self.agente.pos)})
            self.mortes_poco += 1
            self.pontos -= 200
            self._resetar_agente()
            eventos.append({'tipo': 'reset_agente', 'para': [0, 0]})

        return eventos

    def _passo_wumpus(self):
        eventos = []
        if self.wumpus.vivo and not self.wumpus_morto:
            pos_antes = list(self.wumpus.pos)
            self.wumpus.decidir(self.agente.pos)
            eventos.append({'tipo': 'mover_wumpus', 'de': pos_antes, 'para': list(self.wumpus.pos)})
            if self.wumpus.pos == self.agente.pos:
                eventos.append({'tipo': 'captura', 'pos': list(self.wumpus.pos)})
                self.mortes_wumpus += 1
                self.pontos -= 300
                self.wumpus.recompensar_captura()
                self._resetar_agente()
                eventos.append({'tipo': 'reset_agente', 'para': [0, 0]})
        return eventos

    def _resetar_agente(self):
        self.agente.pos = [0, 0]
        if self.agente.tem_ouro:
            self.agente.tem_ouro = False
            x, y = self.ouro_pos
            self.world[x][y] = "O"

    def _verificar_fim(self):
        if self.agente.tem_ouro and self.agente.pos == [0, 0]:
            tempo = int(time.time() - self.inicio)
            self.pontos += 1000 - tempo
            self.terminado = True
            self.venceu = True
            return True
        return False


# ============================================================
#  INTERFACE GRÁFICA (Canvas com movimento fluido e animações)
# ============================================================

class App:
    def __init__(self, root):
        self.root = root
        self.root.title("Agente Wumpus Inteligente - Ambiente Multiagente")

        self.tamanho_var = tk.IntVar(value=6)
        self.wumpus_versao_var = tk.IntVar(value=1)
        self.usar_dilema_var = tk.BooleanVar(value=False)

        self.T_var = tk.StringVar(value="5")
        self.R_var = tk.StringVar(value="3")
        self.P_var = tk.StringVar(value="1")
        self.S_var = tk.StringVar(value="0")
        self.d_var = tk.StringVar(value="3")
        self.r_var = tk.StringVar(value="5")
        self.estrat_agente_var = tk.StringVar(value="aleatoria")
        self.estrat_wumpus_var = tk.StringVar(value="aleatoria")

        self.prioridade_atual = 'agente'
        self.rodando = False
        self.sim = None
        self.token = 0

        # o Wumpus v3 é mantido entre partidas para que ele realmente acumule
        # experiência (aprendizagem só aparece depois de vários episódios)
        self.wumpus_v3 = WumpusAgente(versao=3, tamanho=self.tamanho_var.get())

        self.brisa_marks = {}
        self.fedor_marks = {}
        self.brisa_anim = []
        self.fedor_anim = []
        self.gold_ids = {}
        self.tile_ids = []
        self.agent_items = []
        self.wumpus_items = []
        self.agent_center = (0, 0)
        self.wumpus_center = (0, 0)

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.aba_jogo = ttk.Frame(self.notebook)
        self.aba_dilema = ttk.Frame(self.notebook)
        self.aba_validacao = ttk.Frame(self.notebook)

        self.notebook.add(self.aba_jogo, text="Jogo")
        self.notebook.add(self.aba_dilema, text="Dilema Social (Etapa 7)")
        self.notebook.add(self.aba_validacao, text="Validação (Etapa 8)")

        self._montar_aba_jogo()
        self._montar_aba_dilema()
        self._montar_aba_validacao()

        self.novo_jogo()
        self.root.after(150, self._loop_ambiente)

    # ================= ABA JOGO =================

    def _montar_aba_jogo(self):
        topo = ttk.Frame(self.aba_jogo)
        topo.pack(fill=tk.X, padx=6, pady=4)

        ttk.Label(topo, text="Tamanho:").pack(side=tk.LEFT)
        ttk.Spinbox(topo, from_=4, to=15, width=4, textvariable=self.tamanho_var).pack(side=tk.LEFT, padx=(0, 10))

        ttk.Label(topo, text="Versão do Wumpus:").pack(side=tk.LEFT)
        for v, txt in [(1, "Reativo v1"), (2, "Reativo v2"), (3, "Aprendizagem v3")]:
            ttk.Radiobutton(topo, text=txt, value=v, variable=self.wumpus_versao_var).pack(side=tk.LEFT)

        ttk.Checkbutton(topo, text="Usar prioridade do Dilema Social",
                         variable=self.usar_dilema_var).pack(side=tk.LEFT, padx=10)

        self.lbl_prioridade = ttk.Label(topo, text="Prioridade: Agente")
        self.lbl_prioridade.pack(side=tk.LEFT, padx=10)

        treino = ttk.Frame(self.aba_jogo)
        treino.pack(fill=tk.X, padx=6, pady=(0, 4))
        ttk.Label(treino, text="Pré-treinar Wumpus v3 (episódios rápidos):").pack(side=tk.LEFT)
        self.pretreino_var = tk.IntVar(value=200)
        ttk.Spinbox(treino, from_=50, to=2000, increment=50, width=6,
                    textvariable=self.pretreino_var).pack(side=tk.LEFT, padx=4)
        ttk.Button(treino, text="Treinar agora", command=self._pretreinar_wumpus3).pack(side=tk.LEFT, padx=4)
        self.lbl_treino = ttk.Label(treino, text="Wumpus v3: 0 episódios treinados, 0 estados aprendidos")
        self.lbl_treino.pack(side=tk.LEFT, padx=10)

        canvas_frame = tk.Frame(self.aba_jogo, bg="#1c1410")
        canvas_frame.pack(pady=6)
        self.canvas = tk.Canvas(canvas_frame, bg="#1c1410", highlightthickness=0)
        self.canvas.pack()

        legenda = ttk.Frame(self.aba_jogo)
        legenda.pack(fill=tk.X, padx=6)
        ttk.Label(legenda, text="🤖 Agente   👹 Wumpus   💰 Ouro   🕳 Poço   "
                                 "💨 Brisa   🟢 Fedor   😱 Grito   💥 Morte do Wumpus").pack(side=tk.LEFT)

        stats = ttk.Frame(self.aba_jogo)
        stats.pack(fill=tk.X, padx=6)
        self.lbl_stats = ttk.Label(stats, text="")
        self.lbl_stats.pack(side=tk.LEFT)

        self.log = tk.Text(self.aba_jogo, height=8)
        self.log.pack(fill=tk.BOTH, expand=True, padx=6, pady=4)

        botoes = ttk.Frame(self.aba_jogo)
        botoes.pack(pady=4)
        ttk.Button(botoes, text="Play", command=self.iniciar).pack(side=tk.LEFT, padx=3)
        ttk.Button(botoes, text="Pausar", command=self.pausar).pack(side=tk.LEFT, padx=3)
        ttk.Button(botoes, text="Reset / Novo Jogo", command=self.novo_jogo).pack(side=tk.LEFT, padx=3)
        ttk.Button(botoes, text="Sair", command=self.root.quit).pack(side=tk.LEFT, padx=3)

    # -------------------- construção do tabuleiro --------------------

    def _centro(self, pos):
        i, j = pos
        return (j * self.cell + self.cell / 2, i * self.cell + self.cell / 2)

    def _cor_piso(self, i, j, estado):
        base_a, base_b = "#3a2c22", "#33261d"
        cores = {
            "seguro": ("#3f5c3a", "#375233"),
            "visitado": ("#4a3a28", "#42331f"),
            "suspeito_poco": ("#5c4a1f", "#53421b"),
            "suspeito_wumpus": ("#5c2626", "#521f1f"),
        }
        if estado in cores:
            return cores[estado][(i + j) % 2]
        return base_a if (i + j) % 2 == 0 else base_b

    def _desenhar_poco(self, cx, cy, r):
        ids = [
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#0d0d0d", outline="#2a2a2a", width=2),
            self.canvas.create_oval(cx - r * 0.55, cy - r * 0.4, cx + r * 0.55, cy + r * 0.5,
                                     fill="#000000", outline=""),
        ]
        return ids

    def _desenhar_moeda(self, cx, cy, r):
        ids = [
            self.canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#f2c744", outline="#8a6a10", width=2),
            self.canvas.create_oval(cx - r * 0.7, cy - r * 0.7, cx + r * 0.7, cy + r * 0.7,
                                     fill="", outline="#fff2b0", width=2),
            self.canvas.create_text(cx, cy, text="$", font=("Arial", int(r), "bold"), fill="#8a6a10"),
        ]
        return ids

    def _desenhar_wumpus(self, cx, cy, r):
        ids = []
        ids.append(self.canvas.create_oval(cx - r, cy - r * 0.9, cx + r, cy + r * 0.9,
                                            fill="#7a1f1f", outline="#3d0f0f", width=2))
        ids.append(self.canvas.create_polygon(cx - r * 0.6, cy - r * 0.7, cx - r * 0.2, cy - r * 1.25,
                                               cx - r * 0.05, cy - r * 0.75, fill="#7a1f1f", outline="#3d0f0f"))
        ids.append(self.canvas.create_polygon(cx + r * 0.6, cy - r * 0.7, cx + r * 0.2, cy - r * 1.25,
                                               cx + r * 0.05, cy - r * 0.75, fill="#7a1f1f", outline="#3d0f0f"))
        olho = r * 0.16
        ids.append(self.canvas.create_oval(cx - r * 0.35 - olho, cy - olho, cx - r * 0.35 + olho, cy + olho,
                                            fill="yellow"))
        ids.append(self.canvas.create_oval(cx + r * 0.35 - olho, cy - olho, cx + r * 0.35 + olho, cy + olho,
                                            fill="yellow"))
        ids.append(self.canvas.create_oval(cx - r * 0.35 - olho * 0.4, cy - olho * 0.4,
                                            cx - r * 0.35 + olho * 0.4, cy + olho * 0.4, fill="black"))
        ids.append(self.canvas.create_oval(cx + r * 0.35 - olho * 0.4, cy - olho * 0.4,
                                            cx + r * 0.35 + olho * 0.4, cy + olho * 0.4, fill="black"))
        ids.append(self.canvas.create_line(cx - r * 0.3, cy + r * 0.35, cx, cy + r * 0.55, cx + r * 0.3,
                                            cy + r * 0.35, fill="white", width=2))
        return ids

    def _desenhar_agente(self, cx, cy, r):
        ids = []
        ids.append(self.canvas.create_rectangle(cx - r * 0.55, cy - r * 0.45, cx + r * 0.55, cy + r * 0.55,
                                                  fill="#2e6fbb", outline="#173a63", width=2))
        ids.append(self.canvas.create_oval(cx - r * 0.6, cy - r * 1.0, cx + r * 0.6, cy - r * 0.2,
                                            fill="#4a8fdb", outline="#173a63", width=2))
        olho = r * 0.1
        ids.append(self.canvas.create_oval(cx - r * 0.25 - olho, cy - r * 0.6 - olho, cx - r * 0.25 + olho,
                                            cy - r * 0.6 + olho, fill="white"))
        ids.append(self.canvas.create_oval(cx + r * 0.25 - olho, cy - r * 0.6 - olho, cx + r * 0.25 + olho,
                                            cy - r * 0.6 + olho, fill="white"))
        ids.append(self.canvas.create_line(cx, cy - r * 1.0, cx, cy - r * 1.25, fill="#173a63", width=2))
        ids.append(self.canvas.create_oval(cx - 3, cy - r * 1.3, cx + 3, cy - r * 1.24, fill="#ff5555", outline=""))
        return ids

    def _construir_tabuleiro(self):
        s = self.sim
        t = s.tamanho
        self.cell = max(34, min(64, 640 // t))
        self.canvas.config(width=t * self.cell, height=t * self.cell)
        self.canvas.delete("all")

        self.tile_ids = [[None] * t for _ in range(t)]
        self.gold_ids = {}
        self.brisa_marks = {}
        self.fedor_marks = {}
        self.brisa_anim = []
        self.fedor_anim = []

        for i in range(t):
            for j in range(t):
                x0, y0 = j * self.cell, i * self.cell
                x1, y1 = x0 + self.cell, y0 + self.cell
                tile = self.canvas.create_rectangle(x0, y0, x1, y1,
                                                      fill=self._cor_piso(i, j, None), outline="#150f0a")
                self.tile_ids[i][j] = tile

                r = self.cell * 0.36
                cx, cy = x0 + self.cell / 2, y0 + self.cell / 2
                if s.world[i][j] == "P":
                    self._desenhar_poco(cx, cy, r)
                elif s.world[i][j] == "O":
                    self.gold_ids[(i, j)] = self._desenhar_moeda(cx, cy, r)

        r = self.cell * 0.36
        cx, cy = self._centro(s.agente.pos)
        self.agent_items = self._desenhar_agente(cx, cy, r)
        self.agent_center = (cx, cy)

        cx, cy = self._centro(s.wumpus.pos)
        self.wumpus_items = self._desenhar_wumpus(cx, cy, r)
        self.wumpus_center = (cx, cy)

    def _atualizar_pisos(self):
        s = self.sim
        for i in range(s.tamanho):
            for j in range(s.tamanho):
                estado = s.agente.memoria[i][j] if s.agente.memoria[i][j] != "?" else None
                cor = self._cor_piso(i, j, estado)
                try:
                    self.canvas.itemconfig(self.tile_ids[i][j], fill=cor)
                except Exception:
                    pass

    def _atualizar_stats(self):
        s = self.sim
        self.lbl_stats['text'] = (
            f"Movimentos: {s.movimentos}   Pontos: {s.pontos}   "
            f"Mortes poço: {s.mortes_poco}   Mortes Wumpus: {s.mortes_wumpus}   "
            f"Wumpus vivo: {'sim' if s.wumpus.vivo and not s.wumpus_morto else 'não'}   "
            f"Flecha: {'sim' if s.agente.tem_flecha else 'não'}"
        )

    def _log(self, msg):
        self.log.insert(tk.END, msg + "\n")
        self.log.see(tk.END)

    # -------------------- controle de jogo --------------------

    def novo_jogo(self):
        self.rodando = False
        self.token += 1
        if self.usar_dilema_var.get():
            self.prioridade_atual = self._rodar_dilema_rapido()
        else:
            self.prioridade_atual = 'agente'
        self.lbl_prioridade['text'] = f"Prioridade: {'Agente' if self.prioridade_atual == 'agente' else 'Wumpus'}"

        self.sim = Simulacao(
            tamanho=self.tamanho_var.get(),
            wumpus_versao=self.wumpus_versao_var.get(),
            prioridade=self.prioridade_atual,
            wumpus=self._obter_wumpus_para_jogo(),
        )
        self._construir_tabuleiro()
        self.log.delete(1.0, tk.END)
        self._atualizar_pisos()
        self._atualizar_stats()
        self._atualizar_lbl_treino()

    def _obter_wumpus_para_jogo(self):
        """v3 é reaproveitado entre partidas para manter o que já aprendeu.
        v1 e v2 não têm memória de longo prazo, então usam um novo objeto."""
        if self.wumpus_versao_var.get() == 3:
            self.wumpus_v3.tamanho = self.tamanho_var.get()
            return self.wumpus_v3
        return None

    def _atualizar_lbl_treino(self):
        w = self.wumpus_v3
        self.lbl_treino['text'] = f"Wumpus v3: {w.episodios} episódios treinados, {len(w.q_table)} estados aprendidos"

    def _pretreinar_wumpus3(self):
        self.rodando = False
        n = self.pretreino_var.get()
        tamanho = self.tamanho_var.get()
        self.wumpus_v3.tamanho = tamanho
        limite = tamanho * 50
        for _ in range(n):
            sim = Simulacao(tamanho=tamanho, wumpus_versao=3, prioridade='agente', wumpus=self.wumpus_v3)
            while not sim.terminado and sim.movimentos < limite:
                sim.passo()
        total_episodios = self.wumpus_v3.episodios
        total_estados = len(self.wumpus_v3.q_table)
        self.wumpus_versao_var.set(3)
        self.novo_jogo()
        self._log(f"Wumpus v3 pré-treinado com +{n} episódios "
                   f"(total {total_episodios}, {total_estados} estados na tabela Q).")

    def _rodar_dilema_rapido(self):
        try:
            dil = DilemaPrisioneiro(
                T=float(self.T_var.get()), R=float(self.R_var.get()),
                P=float(self.P_var.get()), S=float(self.S_var.get()),
                disputas=int(self.d_var.get()), rodadas=int(self.r_var.get()),
            )
            vencedor, *_ = dil.jogar_torneio(self.estrat_agente_var.get(), self.estrat_wumpus_var.get())
        except Exception:
            vencedor = 'Agente'
        return 'wumpus' if vencedor == 'Wumpus' else 'agente'

    def iniciar(self):
        if not self.rodando:
            self.rodando = True
            self._loop()

    def pausar(self):
        self.rodando = False

    def _loop(self):
        if not self.rodando:
            return
        if self.sim.terminado:
            self._finalizar_relatorio()
            return
        eventos = self.sim.passo()
        self._executar_eventos(eventos, 0, self.token, self._apos_turno)

    def _apos_turno(self):
        self._atualizar_pisos()
        self._atualizar_stats()
        if not self.rodando:
            return
        if self.sim.terminado:
            self._finalizar_relatorio()
            return
        self.root.after(180, self._loop)

    def _finalizar_relatorio(self):
        self.rodando = False
        self._log("\n===== RELATÓRIO =====")
        self._log(f"Movimentos: {self.sim.movimentos}")
        self._log(f"Mortes poço: {self.sim.mortes_poco}")
        self._log(f"Mortes Wumpus: {self.sim.mortes_wumpus}")
        self._log(f"Pontuação final: {self.sim.pontos}")

    # -------------------- fila de animação de eventos --------------------

    def _executar_eventos(self, eventos, i, token, ao_final):
        if token != self.token:
            return
        if i >= len(eventos):
            ao_final()
            return

        ev = eventos[i]

        def prosseguir():
            self._executar_eventos(eventos, i + 1, token, ao_final)

        t = ev['tipo']
        if t == 'mover_agente':
            self._animar_mover('agente', ev['de'], ev['para'], prosseguir, token)
        elif t == 'mover_wumpus':
            self._animar_mover('wumpus', ev['de'], ev['para'], prosseguir, token)
        elif t == 'brisa':
            self._log("Brisa")
            self._marcar_brisa(ev['pos'])
            prosseguir()
        elif t == 'fedor':
            self._log("Fedor")
            self._marcar_fedor(ev['pos'])
            prosseguir()
        elif t == 'ouro':
            self._animar_coleta_ouro(ev['pos'], prosseguir, token)
        elif t == 'flecha':
            self._log("Atirou flecha!")
            self._animar_flecha(prosseguir, token)
        elif t == 'flecha_matou':
            self._log("Matou o Wumpus!")
            self._animar_morte_wumpus(ev['pos'], prosseguir, token)
        elif t == 'flecha_errou':
            self._log("Errou.")
            prosseguir()
        elif t == 'captura':
            self._log("O Wumpus capturou o Agente! (grito ouvido)")
            self._animar_grito(ev['pos'], prosseguir, token)
        elif t == 'morte_poco':
            self._log("Caiu no poço")
            self._animar_morte_poco(ev['pos'], prosseguir, token)
        elif t == 'reset_agente':
            self._teleportar_agente(ev['para'])
            prosseguir()
        else:
            prosseguir()

    # -------------------- animações --------------------

    def _animar_mover(self, which, de, para, callback, token, passos=8, delay=22):
        items = self.agent_items if which == 'agente' else self.wumpus_items
        x0, y0 = self._centro(de)
        x1, y1 = self._centro(para)
        dx, dy = (x1 - x0) / passos, (y1 - y0) / passos

        def passo(n=0):
            if token != self.token:
                return
            if n >= passos:
                if which == 'agente':
                    self.agent_center = (x1, y1)
                else:
                    self.wumpus_center = (x1, y1)
                callback()
                return
            for it in items:
                try:
                    self.canvas.move(it, dx, dy)
                except Exception:
                    pass
            self.root.after(delay, lambda: passo(n + 1))

        passo()

    def _teleportar_agente(self, para):
        x1, y1 = self._centro(para)
        x0, y0 = self.agent_center
        for it in self.agent_items:
            try:
                self.canvas.itemconfig(it, outline="#173a63")
                self.canvas.move(it, x1 - x0, y1 - y0)
                self.canvas.itemconfig(it, state="normal")
            except Exception:
                pass
        self.agent_center = (x1, y1)

    def _marcar_brisa(self, pos):
        key = tuple(pos)
        if key in self.brisa_marks:
            return
        cx, cy = self._centro(pos)
        x, y = cx - self.cell * 0.28, cy - self.cell * 0.28
        item = self.canvas.create_text(x, y, text="💨", font=("Arial", max(8, int(self.cell * 0.28))))
        self.brisa_marks[key] = item
        self.brisa_anim.append({'id': item, 'x': x, 'y': y, 'fase': random.random() * 6.28})

    def _marcar_fedor(self, pos):
        key = tuple(pos)
        if key in self.fedor_marks:
            return
        cx, cy = self._centro(pos)
        x, y = cx + self.cell * 0.28, cy - self.cell * 0.28
        r = self.cell * 0.09
        item = self.canvas.create_oval(x - r, y - r, x + r, y + r, fill="#4caf50", outline="")
        self.fedor_marks[key] = item
        self.fedor_anim.append({'id': item, 'toggle': False})

    def _loop_ambiente(self):
        t = time.time()
        for b in self.brisa_anim:
            try:
                offset = math.sin(t * 3 + b['fase']) * 3
                self.canvas.coords(b['id'], b['x'], b['y'] + offset)
            except Exception:
                pass
        for f in self.fedor_anim:
            try:
                f['toggle'] = not f['toggle']
                self.canvas.itemconfig(f['id'], fill="#4caf50" if f['toggle'] else "#8bc34a")
            except Exception:
                pass
        self.root.after(150, self._loop_ambiente)

    def _animar_coleta_ouro(self, pos, callback, token):
        key = tuple(pos)
        if key in self.gold_ids:
            for it in self.gold_ids[key]:
                try:
                    self.canvas.delete(it)
                except Exception:
                    pass
            del self.gold_ids[key]
        self._log("Pegou o ouro!")

        cx, cy = self._centro(pos)
        txt = self.canvas.create_text(cx, cy, text="✨", font=("Arial", int(self.cell * 0.6)))

        def sumir(n=0, total=5):
            if token != self.token:
                self.canvas.delete(txt)
                return
            if n >= total:
                self.canvas.delete(txt)
                callback()
                return
            self.canvas.move(txt, 0, -3)
            self.root.after(60, lambda: sumir(n + 1))

        sumir()

    def _animar_flecha(self, callback, token):
        cx, cy = self.agent_center
        seta = self.canvas.create_text(cx, cy - self.cell * 0.6, text="🏹", font=("Arial", int(self.cell * 0.4)))

        def passo(n=0, total=4):
            if token != self.token:
                self.canvas.delete(seta)
                return
            if n >= total:
                self.canvas.delete(seta)
                callback()
                return
            self.canvas.move(seta, 0, -4)
            self.root.after(50, lambda: passo(n + 1))

        passo()

    def _encolher(self, items, cx, cy, callback, token, passos=8, delay=30):
        def passo(n=0):
            if token != self.token:
                return
            if n >= passos:
                for it in items:
                    try:
                        self.canvas.delete(it)
                    except Exception:
                        pass
                callback()
                return
            for it in items:
                try:
                    self.canvas.scale(it, cx, cy, 0.8, 0.8)
                except Exception:
                    pass
            self.root.after(delay, lambda: passo(n + 1))

        passo()

    def _animar_morte_wumpus(self, pos, callback, token):
        cx, cy = self._centro(pos)
        exp = self.canvas.create_oval(cx - 5, cy - 5, cx + 5, cy + 5, fill="#ff8800", outline="")
        boom = self.canvas.create_text(cx, cy - self.cell * 0.7, text="💥", font=("Arial", int(self.cell * 0.5)))

        def crescer(n=0, total=6):
            if token != self.token:
                self.canvas.delete(exp)
                self.canvas.delete(boom)
                return
            if n >= total:
                self.canvas.delete(exp)
                self.canvas.delete(boom)
                self._encolher(list(self.wumpus_items), cx, cy, callback, token)
                return
            self.canvas.coords(exp, cx - 5 - n * 8, cy - 5 - n * 8, cx + 5 + n * 8, cy + 5 + n * 8)
            self.root.after(35, lambda: crescer(n + 1))

        crescer()

    def _animar_grito(self, pos, callback, token):
        cx, cy = self._centro(pos)
        grito = self.canvas.create_text(cx, cy - self.cell * 0.7, text="😱 AAAAH!!",
                                         font=("Arial", max(9, int(self.cell * 0.22)), "bold"), fill="#c1121f")

        def piscar(n=0, total=6):
            if token != self.token:
                try:
                    self.canvas.delete(grito)
                except Exception:
                    pass
                return
            if n >= total:
                self.canvas.delete(grito)
                for it in self.agent_items:
                    try:
                        self.canvas.itemconfig(it, outline="#173a63")
                    except Exception:
                        pass
                callback()
                return
            cor = "#ff0000" if n % 2 == 0 else "#7a1f1f"
            for it in self.agent_items:
                try:
                    self.canvas.itemconfig(it, outline=cor)
                except Exception:
                    pass
            self.canvas.move(grito, 0, -4)
            self.root.after(90, lambda: piscar(n + 1))

        piscar()

    def _animar_morte_poco(self, pos, callback, token):
        cx, cy = self._centro(pos)
        for it in self.agent_items:
            try:
                self.canvas.itemconfig(it, state="hidden")
            except Exception:
                pass
        caveira = self.canvas.create_text(cx, cy, text="💀", font=("Arial", int(self.cell * 0.5)))

        def afundar(n=0, total=6):
            if token != self.token:
                try:
                    self.canvas.delete(caveira)
                except Exception:
                    pass
                return
            if n >= total:
                self.canvas.delete(caveira)
                for it in self.agent_items:
                    try:
                        self.canvas.itemconfig(it, state="normal")
                    except Exception:
                        pass
                callback()
                return
            self.canvas.move(caveira, 0, 2)
            try:
                self.canvas.itemconfig(caveira, font=("Arial", max(6, int(self.cell * 0.5) - n)))
            except Exception:
                pass
            self.root.after(80, lambda: afundar(n + 1))

        afundar()

    # ================= ABA DILEMA (Etapa 7) =================

    def _montar_aba_dilema(self):
        f = self.aba_dilema
        form = ttk.Frame(f)
        form.pack(padx=10, pady=10, anchor="w")

        campos = [
            ("T (Tentação)", self.T_var), ("R (Recompensa)", self.R_var),
            ("P (Punição)", self.P_var), ("S (Otário)", self.S_var),
            ("Disputas (d)", self.d_var), ("Rodadas por disputa (r)", self.r_var),
        ]
        for i, (label, var) in enumerate(campos):
            ttk.Label(form, text=label + ":").grid(row=i, column=0, sticky="w", pady=2)
            ttk.Entry(form, textvariable=var, width=8).grid(row=i, column=1, pady=2, padx=6)

        ttk.Label(form, text="Estratégia do Agente:").grid(row=0, column=2, sticky="w", padx=(20, 0))
        ttk.Combobox(form, textvariable=self.estrat_agente_var, width=15, state="readonly",
                     values=["aleatoria", "sempre_coopera", "sempre_desiste"]).grid(row=0, column=3)

        ttk.Label(form, text="Estratégia do Wumpus:").grid(row=1, column=2, sticky="w", padx=(20, 0))
        ttk.Combobox(form, textvariable=self.estrat_wumpus_var, width=15, state="readonly",
                     values=["aleatoria", "sempre_coopera", "sempre_desiste"]).grid(row=1, column=3)

        ttk.Button(f, text="Executar Torneio", command=self._executar_dilema).pack(pady=6)

        self.txt_dilema = tk.Text(f, height=14)
        self.txt_dilema.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def _executar_dilema(self):
        try:
            dil = DilemaPrisioneiro(
                T=float(self.T_var.get()), R=float(self.R_var.get()),
                P=float(self.P_var.get()), S=float(self.S_var.get()),
                disputas=int(self.d_var.get()), rodadas=int(self.r_var.get()),
            )
        except ValueError:
            self.txt_dilema.insert(tk.END, "Parâmetros inválidos.\n")
            return

        vencedor, va, vw, empates, disputas = dil.jogar_torneio(
            self.estrat_agente_var.get(), self.estrat_wumpus_var.get())

        self.txt_dilema.delete(1.0, tk.END)
        self.txt_dilema.insert(tk.END, f"Tabela: T={dil.T} R={dil.R} P={dil.P} S={dil.S}\n")
        self.txt_dilema.insert(tk.END, f"Disputas={dil.disputas}  Rodadas por disputa={dil.rodadas}\n\n")
        for i, (ta, tw) in enumerate(disputas, 1):
            self.txt_dilema.insert(tk.END, f"Disputa {i}: Agente={ta}  Wumpus={tw}\n")
        self.txt_dilema.insert(tk.END, f"\nVitórias Agente: {va}   Vitórias Wumpus: {vw}   Empates: {empates}\n")
        self.txt_dilema.insert(tk.END, f"VENCEDOR DO TORNEIO: {vencedor}\n")
        self.txt_dilema.insert(tk.END,
            "O vencedor passa a ter prioridade de ação no Jogo "
            "(marque 'Usar prioridade do Dilema Social' na aba Jogo e clique em Reset).\n")

        self.prioridade_atual = 'wumpus' if vencedor == 'Wumpus' else 'agente'

    # ================= ABA VALIDAÇÃO (Etapa 8) =================

    def _montar_aba_validacao(self):
        f = self.aba_validacao
        topo = ttk.Frame(f)
        topo.pack(padx=10, pady=10, anchor="w")

        self.val_v1 = tk.BooleanVar(value=True)
        self.val_v2 = tk.BooleanVar(value=True)
        self.val_v3 = tk.BooleanVar(value=True)
        ttk.Label(topo, text="Versões do Wumpus a testar:").grid(row=0, column=0, columnspan=3, sticky="w")
        ttk.Checkbutton(topo, text="v1 Reativo", variable=self.val_v1).grid(row=1, column=0, sticky="w")
        ttk.Checkbutton(topo, text="v2 Reativo (estado)", variable=self.val_v2).grid(row=1, column=1, sticky="w")
        ttk.Checkbutton(topo, text="v3 Aprendizagem", variable=self.val_v3).grid(row=1, column=2, sticky="w")

        ttk.Label(topo, text="Episódios por versão:").grid(row=2, column=0, sticky="w", pady=(8, 0))
        self.val_n_var = tk.StringVar(value="30")
        ttk.Entry(topo, textvariable=self.val_n_var, width=6).grid(row=2, column=1, sticky="w", pady=(8, 0))

        self.val_dilema_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(topo, text="Incluir Ambiente de Interação Social (Dilema)",
                         variable=self.val_dilema_var).grid(row=3, column=0, columnspan=3, sticky="w", pady=(6, 0))

        ttk.Button(topo, text="Executar Validação", command=self._executar_validacao).grid(
            row=4, column=0, columnspan=3, pady=8)

        colunas = ("versao", "vitoria", "pontos", "movimentos", "poco", "wumpus")
        self.tree = ttk.Treeview(f, columns=colunas, show="headings", height=6)
        titulos = {
            "versao": "Versão", "vitoria": "Taxa Vitória (%)", "pontos": "Pontos médios",
            "movimentos": "Movimentos médios", "poco": "Mortes poço (méd)", "wumpus": "Mortes Wumpus (méd)",
        }
        for c in colunas:
            self.tree.heading(c, text=titulos[c])
            self.tree.column(c, width=140, anchor="center")
        self.tree.pack(fill=tk.X, padx=10, pady=6)

        ttk.Label(f, text=(
            "Parâmetros avaliados e justificativa:\n"
            "• Taxa de vitória: mede a eficácia do Agente em pegar o ouro e retornar vivo.\n"
            "• Pontuação média: resume o desempenho considerando bônus e penalidades (tempo, mortes, ouro).\n"
            "• Movimentos médios: indica a eficiência da exploração guiada pela memória/BFS do Agente.\n"
            "• Mortes por poço (média): mede o risco assumido durante a exploração.\n"
            "• Mortes por Wumpus (média): mede a eficácia ofensiva de cada versão do Wumpus como agente."
        ), justify="left").pack(anchor="w", padx=10, pady=10)

    def _executar_validacao(self):
        for item in self.tree.get_children():
            self.tree.delete(item)

        versoes = []
        if self.val_v1.get(): versoes.append(1)
        if self.val_v2.get(): versoes.append(2)
        if self.val_v3.get(): versoes.append(3)

        try:
            n = max(1, int(self.val_n_var.get()))
        except ValueError:
            n = 30

        tamanho = self.tamanho_var.get()
        usar_dilema = self.val_dilema_var.get()
        limite_movs = tamanho * 50

        for v in versoes:
            wumpus_obj = WumpusAgente(versao=v, tamanho=tamanho)
            vitorias = pocos = wmortes = 0
            pontos_total = mov_total = 0

            for _ in range(n):
                prioridade = self._rodar_dilema_rapido() if usar_dilema else 'agente'
                sim = Simulacao(tamanho=tamanho, wumpus_versao=v, prioridade=prioridade, wumpus=wumpus_obj)
                sim.inicio = time.time()
                while not sim.terminado and sim.movimentos < limite_movs:
                    sim.passo()
                if sim.venceu:
                    vitorias += 1
                pocos += sim.mortes_poco
                wmortes += sim.mortes_wumpus
                pontos_total += sim.pontos
                mov_total += sim.movimentos

            nomes = {1: "v1 Reativo", 2: "v2 Reativo (estado)", 3: "v3 Aprendizagem"}
            self.tree.insert("", tk.END, values=(
                nomes[v], f"{vitorias / n * 100:.1f}", f"{pontos_total / n:.1f}",
                f"{mov_total / n:.1f}", f"{pocos / n:.2f}", f"{wmortes / n:.2f}",
            ))


# ============================================================
#  MAIN
# ============================================================

if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
    