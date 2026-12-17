import os
import random
from io import BytesIO

# Garante funcionamento em servidores sem interface gráfica (ex.: GitHub + Streamlit Cloud)
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import matplotlib.pyplot as plt
import pandas as pd
import pygame
import streamlit as st

# ---------------- Configurações do Jogo ----------------
LARGURA, ALTURA = 560, 440
TAM_BLOCO = 20
ALTURA_HUD = 44
COLS = LARGURA // TAM_BLOCO
LINHAS = (ALTURA - ALTURA_HUD) // TAM_BLOCO

FRUTAS = [
    {"nome": "Maçã", "cor": (231, 76, 60), "emoji": "🍎"},
    {"nome": "Uva", "cor": (155, 89, 182), "emoji": "🍇"},
    {"nome": "Laranja", "cor": (243, 156, 18), "emoji": "🍊"},
    {"nome": "Kiwi", "cor": (130, 201, 30), "emoji": "🥝"},
]

COR_FUNDO = (17, 24, 39)
COR_HUD = (31, 41, 55)
COR_PAREDE = (100, 116, 139)
COR_COBRA = (34, 197, 94)
COR_CABECA = (21, 128, 61)
COR_TEXTO = (248, 250, 252)
COR_GAMEOVER = (250, 204, 21)


def gerar_labirinto() -> set[tuple[int, int]]:
    """Gera paredes externas e obstáculos internos formando um labirinto."""
    paredes: set[tuple[int, int]] = set()

    for x in range(COLS):
        paredes.add((x, 0))
        paredes.add((x, LINHAS - 1))
    for y in range(LINHAS):
        paredes.add((0, y))
        paredes.add((COLS - 1, y))

    # Barreiras internas com passagens
    for x in range(4, 11):
        paredes.add((x, 5))
        paredes.add((COLS - 1 - x, LINHAS - 6))

    for y in range(7, 14):
        paredes.add((7, y))
        paredes.add((COLS - 8, y))

    return paredes


def sortear_fruta(
    cobra: list[tuple[int, int]], paredes: set[tuple[int, int]]
) -> dict:
    """Sorteia posição livre e tipo variado de fruta (vale 1 ponto)."""
    ocupados = set(cobra) | paredes
    livres = [
        (x, y)
        for x in range(1, COLS - 1)
        for y in range(1, LINHAS - 1)
        if (x, y) not in ocupados
    ]
    pos = random.choice(livres) if livres else cobra[0]
    tipo = random.choice(FRUTAS)
    return {"pos": pos, "tipo": tipo}


def iniciar_estado_jogo(paredes: set[tuple[int, int]]) -> None:
    """Inicializa ou reinicia o estado da partida."""
    cx, cy = COLS // 2, LINHAS // 2
    cobra = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
    st.session_state.cobra = cobra
    st.session_state.direcao = (1, 0)  # Direita
    st.session_state.fruta = sortear_fruta(cobra, paredes)
    st.session_state.placar = 0
    st.session_state.game_over = False
    st.session_state.registrada = False


def registrar_partida(placar: int, tamanho: int, ultima_fruta: str) -> None:
    """Salva o resultado da partida no histórico em sessão usando pandas."""
    st.session_state.historico.append(
        {
            "partida": len(st.session_state.historico) + 1,
            "pontuacao": placar,
            "tamanho_cobra": tamanho,
            "ultima_fruta": ultima_fruta,
        }
    )


def avancar_passo(nova_direcao: tuple[int, int] | None, paredes: set[tuple[int, int]]) -> None:
    """Atualiza direção, move a cobrinha, verifica colisões e pontua."""
    if st.session_state.game_over:
        return

    direcao_atual = st.session_state.direcao
    if nova_direcao is not None:
        # Evita inversão direta de 180 graus sobre o próprio pescoço
        if (nova_direcao[0] + direcao_atual[0], nova_direcao[1] + direcao_atual[1]) != (0, 0):
            direcao_atual = nova_direcao
            st.session_state.direcao = direcao_atual

    cobra = st.session_state.cobra
    cab_x, cab_y = cobra[0]
    proxima_cabeca = (cab_x + direcao_atual[0], cab_y + direcao_atual[1])

    # Colisão com o próprio corpo encerra o jogo (e colisão com parede do labirinto também)
    if proxima_cabeca in cobra or proxima_cabeca in paredes:
        st.session_state.game_over = True
        if not st.session_state.registrada:
            registrar_partida(
                st.session_state.placar,
                len(cobra),
                st.session_state.fruta["tipo"]["nome"],
            )
            st.session_state.registrada = True
        return

    cobra.insert(0, proxima_cabeca)
    fruta_pos = st.session_state.fruta["pos"]

    if proxima_cabeca == fruta_pos:
        st.session_state.placar += 1  # Cada fruta = 1 ponto
        st.session_state.fruta = sortear_fruta(cobra, paredes)
    else:
        cobra.pop()


def renderizar_frame_pygame(paredes: set[tuple[int, int]]) -> bytes:
    """Desenha o estado atual do jogo com pygame e retorna PNG em bytes."""
    pygame.init()
    superficie = pygame.Surface((LARGURA, ALTURA))
    superficie.fill(COR_FUNDO)

    fonte_hud = pygame.font.SysFont("arial", 18, bold=True)
    fonte_titulo = pygame.font.SysFont("arial", 34, bold=True)
    fonte_sub = pygame.font.SysFont("arial", 18, bold=True)

    # HUD / Placar durante o jogo
    pygame.draw.rect(superficie, COR_HUD, (0, 0, LARGURA, ALTURA_HUD))
    fruta_atual = st.session_state.fruta["tipo"]
    texto_placar = fonte_hud.render(
        f"Placar: {st.session_state.placar}   |   Tamanho: {len(st.session_state.cobra)}   |   Fruta: {fruta_atual['nome']}",
        True,
        COR_TEXTO,
    )
    superficie.blit(texto_placar, (14, 12))

    # Labirinto
    for px, py in paredes:
        pygame.draw.rect(
            superficie,
            COR_PAREDE,
            (px * TAM_BLOCO, py * TAM_BLOCO + ALTURA_HUD, TAM_BLOCO, TAM_BLOCO),
        )

    # Fruta variada
    fx, fy = st.session_state.fruta["pos"]
    pygame.draw.circle(
        superficie,
        fruta_atual["cor"],
        (fx * TAM_BLOCO + TAM_BLOCO // 2, fy * TAM_BLOCO + ALTURA_HUD + TAM_BLOCO // 2),
        TAM_BLOCO // 2 - 2,
    )

    # Cobrinha
    for idx, (cx, cy) in enumerate(st.session_state.cobra):
        cor_seg = COR_CABECA if idx == 0 else COR_COBRA
        pygame.draw.rect(
            superficie,
            cor_seg,
            (cx * TAM_BLOCO + 1, cy * TAM_BLOCO + ALTURA_HUD + 1, TAM_BLOCO - 2, TAM_BLOCO - 2),
            border_radius=4,
        )

    # Tela de Fim de Jogo
    if st.session_state.game_over:
        overlay = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 175))
        superficie.blit(overlay, (0, 0))

        lbl_fim = fonte_titulo.render("FIM DE JOGO", True, COR_GAMEOVER)
        lbl_pts = fonte_sub.render(
            f"Pontuação final: {st.session_state.placar}", True, COR_TEXTO
        )
        superficie.blit(lbl_fim, lbl_fim.get_rect(center=(LARGURA // 2, ALTURA // 2 - 22)))
        superficie.blit(lbl_pts, lbl_pts.get_rect(center=(LARGURA // 2, ALTURA // 2 + 18)))

    buf = BytesIO()
    pygame.image.save(superficie, buf, "PNG")
    pygame.quit()
    return buf.getvalue()


def main() -> None:
    st.set_page_config(page_title="Labirinto das Cobrinhas", layout="centered")
    st.title("🐍 Labirinto das Cobrinhas")
    st.caption("Use as setas direcionais (ou os botões abaixo) para mover e a tecla **B** / botão **Reiniciar** para recomeçar.")

    if "historico" not in st.session_state:
        st.session_state.historico = []

    paredes = gerar_labirinto()
    if "cobra" not in st.session_state:
        iniciar_estado_jogo(paredes)

    # Captura atalho "B" e setas via query params (quando acionado pelo script de teclado)
    comando_teclado = st.query_params.get("cmd")
    if comando_teclado == "B":
        iniciar_estado_jogo(paredes)
        st.query_params.clear()
    elif comando_teclado in {"UP", "DOWN", "LEFT", "RIGHT"}:
        mapa_dir = {
            "UP": (0, -1),
            "DOWN": (0, 1),
            "LEFT": (-1, 0),
            "RIGHT": (1, 0),
        }
        avancar_passo(mapa_dir[comando_teclado], paredes)
        st.query_params.clear()

    # Listener leve de teclado no navegador para Setas e tecla "B"
    st.components.v1.html(
        """
        <script>
        const doc = window.parent.document;
        if (!doc.__snakeKeyListenerAttached) {
            doc.__snakeKeyListenerAttached = true;
            doc.addEventListener("keydown", function(e) {
                const mapKeys = {
                    "ArrowUp": "UP",
                    "ArrowDown": "DOWN",
                    "ArrowLeft": "LEFT",
                    "ArrowRight": "RIGHT",
                    "b": "B",
                    "B": "B"
                };
                if (mapKeys[e.key]) {
                    e.preventDefault();
                    const url = new URL(window.parent.location.href);
                    url.searchParams.set("cmd", mapKeys[e.key]);
                    window.parent.location.href = url.toString();
                }
            });
        }
        </script>
        """,
        height=0,
    )

    # Placar em tempo real acima do tabuleiro
    col_p1, col_p2, col_p3 = st.columns(3)
    col_p1.metric("Placar", st.session_state.placar)
    col_p2.metric("Tamanho", len(st.session_state.cobra))
    col_p3.metric(
        "Fruta Atual",
        f"{st.session_state.fruta['tipo']['emoji']} {st.session_state.fruta['tipo']['nome']}",
    )

    # Exibe o quadro renderizado pelo pygame
    img_bytes = renderizar_frame_pygame(paredes)
    st.image(img_bytes, use_container_width=True)

    # Mensagem explícita de Fim de Jogo + Botão Reiniciar
    if st.session_state.game_over:
        st.error(f"FIM DE JOGO! Você marcou {st.session_state.placar} ponto(s).")

    if st.button("🔄 Reiniciar", type="primary", use_container_width=True):
        iniciar_estado_jogo(paredes)
        st.rerun()

    # Controles direcionais na tela (úteis no navegador)
    st.write("**Controles direcionais:**")
    c1, c2, c3, c4 = st.columns(4)
    if c1.button("⬅️ Esquerda"):
        avancar_passo((-1, 0), paredes)
        st.rerun()
    if c2.button("⬆️ Cima"):
        avancar_passo((0, -1), paredes)
        st.rerun()
    if c3.button("⬇️ Baixo"):
        avancar_passo((0, 1), paredes)
        st.rerun()
    if c4.button("➡️ Direita"):
        avancar_passo((1, 0), paredes)
        st.rerun()

    # Histórico com pandas e visualização 3D com matplotlib
    if st.session_state.historico:
        st.divider()
        st.subheader("📊 Histórico de Partidas e Gráfico 3D")
        df = pd.DataFrame(st.session_state.historico)
        st.dataframe(df, use_container_width=True, hide_index=True)

        fig = plt.figure(figsize=(6.5, 4.5))
        ax = fig.add_subplot(111, projection="3d")
        ax.scatter(
            df["partida"],
            df["tamanho_cobra"],
            df["pontuacao"],
            c=df["pontuacao"],
            cmap="plasma",
            s=70,
        )
        ax.set_xlabel("Partida")
        ax.set_ylabel("Tamanho")
        ax.set_zlabel("Placar")
        ax.set_title("Partida × Tamanho × Placar (3D)")
        st.pyplot(fig)


if __name__ == "__main__":
    main()
