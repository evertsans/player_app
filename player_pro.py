# @CodeScene(disable:"Lines of Code in a Single File")
"""
PLAYER DE MÚSICA PROFISSIONAL - VERSÃO COMPLETA
Com favoritos, busca, estatísticas, temas e mais!
"""
import os
import random
import sys
import subprocess
import threading
import time
import json
from pathlib import Path
from datetime import datetime
from collections import Counter

# CustomTkinter
try:
    import customtkinter as ctk
except ImportError:
    print("❌ Instale: py -3.12 -m pip install customtkinter")
    sys.exit(1)

# Pygame
try:
    import pygame
    pygame.mixer.init()
    PYGAME_OK = True
except ImportError:
    PYGAME_OK = False

# Mutagen
try:
    from mutagen.mp3 import MP3
    from mutagen.wave import WAVE
    from mutagen.flac import FLAC
    from mutagen.oggvorbis import OggVorbis
    from mutagen.mp4 import MP4
    MUTAGEN_OK = True
except ImportError:
    MUTAGEN_OK = False

# Matplotlib para gráficos
try:
    import matplotlib
    matplotlib.use('TkAgg')
    from matplotlib.figure import Figure
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
    import matplotlib.pyplot as plt
    MATPLOTLIB_OK = True
except ImportError:
    MATPLOTLIB_OK = False

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# ============================================================
# TEMAS
# ============================================================
class Temas:
    TEMAS = {
        "Catppuccin (Padrão)": {
            "BG_DARK": "#1e1e2e", "BG_MEDIUM": "#282838", "BG_LIGHT": "#313145",
            "ACCENT": "#89b4fa", "ACCENT_HOVER": "#74a8f0",
            "TEXT": "#cdd6f4", "TEXT_DIM": "#7f849c",
            "SUCCESS": "#a6e3a1", "DANGER": "#f38ba8", "WARNING": "#f9e2af"
        },
        "Dracula": {
            "BG_DARK": "#282a36", "BG_MEDIUM": "#343746", "BG_LIGHT": "#44475a",
            "ACCENT": "#bd93f9", "ACCENT_HOVER": "#a679e0",
            "TEXT": "#f8f8f2", "TEXT_DIM": "#6272a4",
            "SUCCESS": "#50fa7b", "DANGER": "#ff5555", "WARNING": "#f1fa8c"
        },
        "Nord": {
            "BG_DARK": "#2e3440", "BG_MEDIUM": "#3b4252", "BG_LIGHT": "#434c5e",
            "ACCENT": "#88c0d0", "ACCENT_HOVER": "#7fb3c2",
            "TEXT": "#eceff4", "TEXT_DIM": "#4c566a",
            "SUCCESS": "#a3be8c", "DANGER": "#bf616a", "WARNING": "#ebcb8b"
        },
        "Tokyo Night": {
            "BG_DARK": "#1a1b26", "BG_MEDIUM": "#24283b", "BG_LIGHT": "#414868",
            "ACCENT": "#7aa2f7", "ACCENT_HOVER": "#5a82d7",
            "TEXT": "#c0caf5", "TEXT_DIM": "#565f89",
            "SUCCESS": "#9ece6a", "DANGER": "#f7768e", "WARNING": "#e0af68"
        },
        "Gruvbox": {
            "BG_DARK": "#1d2021", "BG_MEDIUM": "#282828", "BG_LIGHT": "#3c3836",
            "ACCENT": "#fabd2f", "ACCENT_HOVER": "#d79921",
            "TEXT": "#ebdbb2", "TEXT_DIM": "#928374",
            "SUCCESS": "#b8bb26", "DANGER": "#fb4934", "WARNING": "#fe8019"
        },
        "Claro": {
            "BG_DARK": "#f5f5f5", "BG_MEDIUM": "#ffffff", "BG_LIGHT": "#e0e0e0",
            "ACCENT": "#2196f3", "ACCENT_HOVER": "#1976d2",
            "TEXT": "#212121", "TEXT_DIM": "#757575",
            "SUCCESS": "#4caf50", "DANGER": "#f44336", "WARNING": "#ff9800"
        }
    }
    
    def __init__(self, nome="Catppuccin (Padrão)"):
        self.nome = nome
        self.aplicar(nome)
    
    def aplicar(self, nome):
        tema = self.TEMAS.get(nome, self.TEMAS["Catppuccin (Padrão)"])
        for chave, valor in tema.items():
            setattr(self, chave, valor)


# ============================================================
# CLASSE PRINCIPAL
# ============================================================
class PlayerPro(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        # Configuração da janela
        self.title("🎵 Player de Música Profissional")
        self.geometry("1000x750")
        self.minsize(900, 700)
        
        # Carrega configurações
        self.config_file = "player_pro_config.json"
        self.favoritos_file = "favoritos.json"
        self.historico_file = "historico.json"
        
        self.carregar_configuracoes()
        
        # Tema
        self.tema = Temas(self.config.get('tema', 'Catppuccin (Padrão)'))
        
        # Aplica ícone
        self.aplicar_icone()
        
        # Estado
        self.playlist = []
        self.playlist_filtrada = []
        self.indice_atual = 0
        self.tocando = False
        self.pausado = False
        self.rodando = True
        self.duracao_atual = 0
        self.posicao_atual = 0
        self.repetir = False
        self.termos_busca = ""
        self.filtro_favoritos = False
        
        # Carrega dados salvos
        self.favoritos = self.carregar_json(self.favoritos_file, [])
        self.historico = self.carregar_json(self.historico_file, [])
        
        # Cria interface
        self.criar_interface()
        
        # Configurações finais
        self.protocol("WM_DELETE_WINDOW", self.ao_fechar)
        
        # Thread de monitoramento
        if PYGAME_OK:
            threading.Thread(target=self.monitorar_progresso, daemon=True).start()
        
        # Atalhos
        self.configurar_atalhos()
        
        # Status inicial
        self.atualizar_status("✅ Player pronto! Abra uma pasta para começar")
        
        # Carrega pasta anterior
        self.after(500, self.tentar_carregar_pasta_anterior)
    
    # ============================================================
    # PERSISTÊNCIA
    # ============================================================
    def carregar_json(self, arquivo, padrao):
        """Carrega arquivo JSON"""
        try:
            if os.path.exists(arquivo):
                with open(arquivo, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Erro ao carregar {arquivo}: {e}")
        return padrao
    
    def salvar_json(self, arquivo, dados):
        """Salva arquivo JSON"""
        try:
            with open(arquivo, 'w', encoding='utf-8') as f:
                json.dump(dados, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Erro ao salvar {arquivo}: {e}")
    
    def carregar_configuracoes(self):
        """Carrega configurações salvas"""
        padrao = {
            'volume': 0.7,
            'modo_aleatorio': True,
            'pasta_musicas': '',
            'tema': 'Catppuccin (Padrão)'
        }
        self.config = self.carregar_json(self.config_file, padrao)
        self.volume = self.config.get('volume', 0.7)
        self.modo_aleatorio = self.config.get('modo_aleatorio', True)
        self.pasta_musicas = self.config.get('pasta_musicas', '')
    
    def salvar_configuracoes(self):
        """Salva configurações"""
        self.config.update({
            'volume': self.volume,
            'modo_aleatorio': self.modo_aleatorio,
            'pasta_musicas': self.pasta_musicas,
            'tema': self.tema.nome
        })
        self.salvar_json(self.config_file, self.config)
    
    def aplicar_icone(self):
        """Aplica ícone na janela"""
        try:
            if os.path.exists('music.ico') and sys.platform == "win32":
                self.iconbitmap('music.ico')
        except Exception as e:
            print(f"Ícone: {e}")
    
    def configurar_atalhos(self):
        """Atalhos de teclado"""
        self.bind('<space>', lambda e: self.toggle_play())
        self.bind('<Right>', lambda e: self.proxima())
        self.bind('<Left>', lambda e: self.anterior())
        self.bind('<Control-o>', lambda e: self.escolher_pasta())
        self.bind('<Control-f>', lambda e: self.entry_busca.focus())
        self.bind('<Escape>', lambda e: self.ao_fechar())
        self.bind('<Control-r>', lambda e: self.toggle_repetir())
        self.bind('<F1>', lambda e: self.mostrar_sobre())
    
    # ============================================================
    # INTERFACE PRINCIPAL
    # ============================================================
    def criar_interface(self):
        """Cria toda a interface"""
        
        # ===== CABEÇALHO =====
        self.criar_cabecalho()
        
        # ===== CONTEÚDO PRINCIPAL (2 colunas) =====
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill='both', expand=True, padx=15, pady=(0, 10))
        
        # Coluna esquerda - player
        coluna_esq = ctk.CTkFrame(container, fg_color="transparent", width=600)
        coluna_esq.pack(side='left', fill='both', expand=True, padx=(0, 8))
        coluna_esq.pack_propagate(False)
        
        self.criar_card_musica(coluna_esq)
        self.criar_barra_progresso(coluna_esq)
        self.criar_controles(coluna_esq)
        self.criar_volume(coluna_esq)
        self.criar_acoes(coluna_esq)
        
        # Coluna direita - busca e favoritos
        coluna_dir = ctk.CTkFrame(container, fg_color="transparent", width=350)
        coluna_dir.pack(side='right', fill='both', padx=(8, 0))
        coluna_dir.pack_propagate(False)
        
        self.criar_painel_busca(coluna_dir)
        self.criar_painel_favoritos(coluna_dir)
        
        # ===== STATUS BAR =====
        self.lbl_status = ctk.CTkLabel(
            self,
            text="Pronto",
            font=ctk.CTkFont(size=11),
            text_color=self.tema.TEXT_DIM,
            anchor='w',
            height=28,
            fg_color=self.tema.BG_MEDIUM,
            corner_radius=0
        )
        self.lbl_status.pack(fill='x', side='bottom')
    
    def criar_cabecalho(self):
        """Cria cabeçalho com menu de tema"""
        header = ctk.CTkFrame(self, height=70, corner_radius=0, fg_color=self.tema.BG_MEDIUM)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        # Título
        ctk.CTkLabel(
            header,
            text="🎵  Player de Música Profissional",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self.tema.TEXT
        ).pack(side='left', padx=20, pady=15)
        
        # Menu de temas
        ctk.CTkLabel(
            header,
            text="🎨",
            font=ctk.CTkFont(size=16),
            text_color=self.tema.TEXT
        ).pack(side='right', padx=(10, 5))
        
        self.menu_temas = ctk.CTkOptionMenu(
            header,
            values=list(Temas.TEMAS.keys()),
            command=self.mudar_tema,
            width=180,
            height=32,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.BG_LIGHT,
            button_color=self.tema.ACCENT,
            button_hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.TEXT
        )
        self.menu_temas.set(self.tema.nome)
        self.menu_temas.pack(side='right', padx=(0, 15), pady=18)
    
    def criar_card_musica(self, parent):
        """Card da música atual"""
        card = ctk.CTkFrame(parent, corner_radius=15, fg_color=self.tema.BG_MEDIUM)
        card.pack(fill='x', pady=(15, 10))
        
        # Ícone
        icone_frame = ctk.CTkFrame(card, width=110, height=110,
                                    corner_radius=15, fg_color=self.tema.BG_LIGHT)
        icone_frame.pack(side='left', padx=18, pady=18)
        icone_frame.pack_propagate(False)
        
        self.lbl_icone = ctk.CTkLabel(
            icone_frame, text="🎵",
            font=ctk.CTkFont(size=50),
            text_color=self.tema.ACCENT
        )
        self.lbl_icone.place(relx=0.5, rely=0.5, anchor='center')
        
        # Info
        info = ctk.CTkFrame(card, fg_color="transparent")
        info.pack(side='left', fill='both', expand=True, padx=10, pady=18)
        
        self.lbl_musica = ctk.CTkLabel(
            info,
            text="Nenhuma música",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=self.tema.TEXT,
            anchor='w',
            justify='left',
            wraplength=350
        )
        self.lbl_musica.pack(anchor='w')
        
        self.lbl_artista = ctk.CTkLabel(
            info, text="Selecione uma pasta para começar",
            font=ctk.CTkFont(size=11),
            text_color=self.tema.TEXT_DIM,
            anchor='w'
        )
        self.lbl_artista.pack(anchor='w', pady=(5, 0))
        
        self.lbl_contador = ctk.CTkLabel(
            info, text="0 / 0",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=self.tema.ACCENT,
            anchor='w'
        )
        self.lbl_contador.pack(anchor='w', pady=(5, 0))
        
        # Botão favorito (coração)
        self.btn_fav_card = ctk.CTkButton(
            card,
            text="♡",
            width=45, height=45,
            font=ctk.CTkFont(size=24),
            fg_color="transparent",
            hover_color=self.tema.BG_LIGHT,
            text_color=self.tema.DANGER,
            corner_radius=22,
            command=self.toggle_favorito_atual
        )
        self.btn_fav_card.pack(side='right', padx=18, pady=18)
    
    def criar_barra_progresso(self, parent):
        """Barra de progresso com tempos"""
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill='x', padx=5, pady=(5, 0))
        
        # Tempo atual
        self.lbl_tempo_atual = ctk.CTkLabel(
            frame, text="0:00",
            font=ctk.CTkFont(size=11),
            text_color=self.tema.TEXT_DIM,
            width=45
        )
        self.lbl_tempo_atual.pack(side='left')
        
        # Barra
        self.progresso = ctk.CTkProgressBar(
            frame,
            height=10,
            corner_radius=5,
            progress_color=self.tema.ACCENT,
            fg_color=self.tema.BG_LIGHT
        )
        self.progresso.pack(side='left', fill='x', expand=True, padx=10)
        self.progresso.set(0)
        
        # Tempo total
        self.lbl_tempo_total = ctk.CTkLabel(
            frame, text="0:00",
            font=ctk.CTkFont(size=11),
            text_color=self.tema.TEXT_DIM,
            width=45
        )
        self.lbl_tempo_total.pack(side='right')
    
    def criar_controles(self, parent):
        """Botões de controle principais"""
        controles = ctk.CTkFrame(parent, fg_color="transparent")
        controles.pack(pady=15)
        
        # Anterior
        self.btn_anterior = ctk.CTkButton(
            controles, text="⏮",
            width=55, height=55,
            font=ctk.CTkFont(size=24),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            corner_radius=28,
            command=self.anterior
        )
        self.btn_anterior.pack(side='left', padx=5)
        
        # Play/Pause
        self.btn_play = ctk.CTkButton(
            controles, text="▶",
            width=70, height=70,
            font=ctk.CTkFont(size=30, weight="bold"),
            fg_color=self.tema.ACCENT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK,
            corner_radius=35,
            command=self.toggle_play
        )
        self.btn_play.pack(side='left', padx=10)
        
        # Próxima
        self.btn_proxima = ctk.CTkButton(
            controles, text="⏭",
            width=55, height=55,
            font=ctk.CTkFont(size=24),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            corner_radius=28,
            command=self.proxima
        )
        self.btn_proxima.pack(side='left', padx=5)
        
        # Aleatório
        self.btn_aleatorio = ctk.CTkButton(
            controles, text="🔀",
            width=50, height=50,
            font=ctk.CTkFont(size=18),
            fg_color=self.tema.ACCENT if self.modo_aleatorio else self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK if self.modo_aleatorio else self.tema.TEXT,
            corner_radius=25,
            command=self.toggle_aleatorio
        )
        self.btn_aleatorio.pack(side='left', padx=(20, 5))
        
        # Repetir
        self.btn_repetir = ctk.CTkButton(
            controles, text="🔁",
            width=50, height=50,
            font=ctk.CTkFont(size=18),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            corner_radius=25,
            command=self.toggle_repetir
        )
        self.btn_repetir.pack(side='left', padx=5)
        
        # Parar
        self.btn_parar = ctk.CTkButton(
            controles, text="⏹",
            width=50, height=50,
            font=ctk.CTkFont(size=20),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.DANGER,
            text_color=self.tema.TEXT,
            corner_radius=25,
            command=self.parar
        )
        self.btn_parar.pack(side='left', padx=5)
    
    def criar_volume(self, parent):
        """Slider de volume"""
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill='x', padx=5, pady=8)
        
        ctk.CTkLabel(
            frame, text="🔊",
            font=ctk.CTkFont(size=18),
            text_color=self.tema.TEXT
        ).pack(side='left', padx=(0, 10))
        
        self.slider_volume = ctk.CTkSlider(
            frame,
            from_=0, to=100,
            width=200, height=18,
            progress_color=self.tema.ACCENT,
            button_color=self.tema.ACCENT,
            button_hover_color=self.tema.ACCENT_HOVER,
            fg_color=self.tema.BG_LIGHT,
            command=self.alterar_volume
        )
        self.slider_volume.set(self.volume * 100)
        self.slider_volume.pack(side='left')
        
        self.lbl_volume = ctk.CTkLabel(
            frame, text=f"{int(self.volume * 100)}%",
            font=ctk.CTkFont(size=12),
            text_color=self.tema.TEXT,
            width=45
        )
        self.lbl_volume.pack(side='left', padx=10)
    
    def criar_acoes(self, parent):
        """Botões de ação"""
        acoes = ctk.CTkFrame(parent, fg_color="transparent")
        acoes.pack(fill='x', pady=10)
        
        self.btn_abrir = ctk.CTkButton(
            acoes, text="📁  Abrir Pasta",
            height=40, width=130,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.tema.ACCENT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK,
            corner_radius=10,
            command=self.escolher_pasta
        )
        self.btn_abrir.pack(side='left', padx=(0, 6))
        
        self.btn_playlist = ctk.CTkButton(
            acoes, text="📋  Playlist",
            height=40, width=120,
            font=ctk.CTkFont(size=12),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            corner_radius=10,
            command=self.mostrar_playlist
        )
        self.btn_playlist.pack(side='left', padx=6)
        
        self.btn_stats = ctk.CTkButton(
            acoes, text="📊  Estatísticas",
            height=40, width=130,
            font=ctk.CTkFont(size=12),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            corner_radius=10,
            command=self.mostrar_estatisticas
        )
        self.btn_stats.pack(side='left', padx=6)
        
        self.btn_reorganizar = ctk.CTkButton(
            acoes, text="🔄",
            height=40, width=50,
            font=ctk.CTkFont(size=16),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            corner_radius=10,
            command=self.reorganizar
        )
        self.btn_reorganizar.pack(side='left', padx=6)
    
    def criar_painel_busca(self, parent):
        """Painel de busca"""
        frame = ctk.CTkFrame(parent, corner_radius=15, fg_color=self.tema.BG_MEDIUM)
        frame.pack(fill='x', pady=(15, 8))
        
        ctk.CTkLabel(
            frame, text="🔍  Buscar Música",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.tema.TEXT
        ).pack(anchor='w', padx=15, pady=(12, 5))
        
        # Campo de busca
        self.entry_busca = ctk.CTkEntry(
            frame,
            placeholder_text="Digite o nome da música...",
            height=38,
            font=ctk.CTkFont(size=12),
            fg_color=self.tema.BG_LIGHT,
            border_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            placeholder_text_color=self.tema.TEXT_DIM
        )
        self.entry_busca.pack(fill='x', padx=15, pady=5)
        self.entry_busca.bind('<KeyRelease>', self.filtrar_busca)
        
        # Info da busca
        self.lbl_busca_info = ctk.CTkLabel(
            frame, text="",
            font=ctk.CTkFont(size=10),
            text_color=self.tema.TEXT_DIM
        )
        self.lbl_busca_info.pack(anchor='w', padx=15, pady=(0, 10))
    
    def criar_painel_favoritos(self, parent):
        """Painel de favoritos"""
        frame = ctk.CTkFrame(parent, corner_radius=15, fg_color=self.tema.BG_MEDIUM)
        frame.pack(fill='both', expand=True, pady=(8, 15))
        
        # Header
        header_fav = ctk.CTkFrame(frame, fg_color="transparent")
        header_fav.pack(fill='x', padx=15, pady=(12, 5))
        
        ctk.CTkLabel(
            header_fav,
            text="❤️  Favoritos",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=self.tema.TEXT
        ).pack(side='left')
        
        self.btn_filtro_fav = ctk.CTkButton(
            header_fav,
            text="Mostrar só favoritas",
            width=140, height=26,
            font=ctk.CTkFont(size=10),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            corner_radius=8,
            command=self.toggle_filtro_favoritos
        )
        self.btn_filtro_fav.pack(side='right')
        
        # Contador
        self.lbl_fav_contador = ctk.CTkLabel(
            frame, text="0 favoritas",
            font=ctk.CTkFont(size=10),
            text_color=self.tema.TEXT_DIM,
            anchor='w'
        )
        self.lbl_fav_contador.pack(anchor='w', padx=15, pady=(0, 8))
        
        # Lista scrollável
        self.lista_fav = ctk.CTkScrollableFrame(
            frame,
            fg_color=self.tema.BG_LIGHT,
            corner_radius=10
        )
        self.lista_fav.pack(fill='both', expand=True, padx=15, pady=(0, 15))
        
        self.atualizar_lista_favoritos()
    
    # ============================================================
    # LÓGICA DE MÚSICA
    # ============================================================
    def tentar_carregar_pasta_anterior(self):
        """Tenta carregar pasta anterior automaticamente"""
        if self.pasta_musicas and os.path.exists(self.pasta_musicas):
            self.atualizar_status(f"💡 Última pasta: {self.pasta_musicas}")
    
    def escolher_pasta(self):
        """Escolhe pasta de músicas"""
        from tkinter import filedialog
        pasta = filedialog.askdirectory(
            title="Escolha a pasta com suas músicas",
            initialdir=self.pasta_musicas or os.path.expanduser("~")
        )
        if pasta:
            self.carregar_musicas(pasta)
    
    def carregar_musicas(self, pasta):
        """Carrega músicas da pasta"""
        self.atualizar_status("🔍 Buscando músicas...")
        self.update()
        
        self.pasta_musicas = pasta
        self.playlist = []
        
        formatos = ('.mp3', '.wav', '.ogg', '.m4a', '.flac')
        
        try:
            for raiz, _, arquivos in os.walk(pasta):
                for arquivo in arquivos:
                    if arquivo.lower().endswith(formatos):
                        self.playlist.append(os.path.join(raiz, arquivo))
        except Exception as e:
            self.mostrar_mensagem("Erro", f"Erro: {e}")
            return
        
        if not self.playlist:
            self.mostrar_mensagem("Nenhuma música", 
                                 f"Nenhuma música encontrada em:\n{pasta}")
            return
        
        if self.modo_aleatorio:
            random.shuffle(self.playlist)
        
        self.playlist_filtrada = self.playlist.copy()
        self.indice_atual = 0
        
        self.atualizar_status(f"✅ {len(self.playlist)} músicas carregadas!")
        self.atualizar_contador()
        self.mostrar_musica_atual()
        self.salvar_configuracoes()
        
        self.after(300, self.tocar)
    
    def obter_duracao(self, caminho):
        """Obtém duração em segundos"""
        if not MUTAGEN_OK:
            return 0
        try:
            ext = os.path.splitext(caminho)[1].lower()
            if ext == '.mp3': audio = MP3(caminho)
            elif ext == '.wav': audio = WAVE(caminho)
            elif ext == '.flac': audio = FLAC(caminho)
            elif ext == '.ogg': audio = OggVorbis(caminho)
            elif ext in ('.m4a', '.mp4'): audio = MP4(caminho)
            else: return 0
            return int(audio.info.length)
        except:
            return 0
    
    def formatar_tempo(self, segundos):
        """Formata segundos"""
        if segundos < 0: segundos = 0
        return f"{int(segundos // 60)}:{int(segundos % 60):02d}"
    
    def atualizar_status(self, msg):
        self.lbl_status.configure(text=msg)
        self.update_idletasks()
    
    def atualizar_contador(self):
        if self.playlist_filtrada:
            self.lbl_contador.configure(
                text=f"🎵 {self.indice_atual + 1} / {len(self.playlist_filtrada)}"
            )
        else:
            self.lbl_contador.configure(text="0 / 0")
    
    def mostrar_musica_atual(self):
        """Atualiza UI com música atual"""
        if not self.playlist_filtrada:
            return
        
        musica = self.playlist_filtrada[self.indice_atual]
        nome = os.path.splitext(os.path.basename(musica))[0]
        pasta_nome = os.path.basename(os.path.dirname(musica))
        
        if len(nome) > 45:
            nome = nome[:42] + "..."
        
        self.lbl_musica.configure(text=nome)
        self.lbl_artista.configure(text=f"📁 {pasta_nome}")
        self.atualizar_contador()
        
        # Atualiza ícone do favorito
        if self.e_favorito(musica):
            self.btn_fav_card.configure(text="❤️")
        else:
            self.btn_fav_card.configure(text="♡")
        
        # Duração
        self.duracao_atual = self.obter_duracao(musica)
        self.lbl_tempo_total.configure(text=self.formatar_tempo(self.duracao_atual))
        self.lbl_tempo_atual.configure(text="0:00")
        self.progresso.set(0)
    
    def tocar(self):
        """Toca música atual"""
        if not self.playlist_filtrada:
            self.escolher_pasta()
            return
        
        musica = self.playlist_filtrada[self.indice_atual]
        nome = os.path.basename(musica)
        
        self._parar_player_anterior()
        
        if PYGAME_OK:
            try:
                pygame.mixer.music.load(musica)
                pygame.mixer.music.set_volume(self.volume)
                pygame.mixer.music.play()
                
                self.tocando = True
                self.pausado = False
                self.btn_play.configure(text="⏸")
                self.atualizar_status(f"▶ {nome}")
                self.mostrar_musica_atual()
                
                # Registra no histórico
                self.registrar_historico(musica)
                
            except Exception as e:
                self.atualizar_status(f"❌ {e}")
                self.after(1500, self.proxima)
        else:
            # Modo compatibilidade
            try:
                if sys.platform == "win32":
                    os.startfile(musica)
                elif sys.platform == "darwin":
                    subprocess.Popen(["afplay", musica])
                else:
                    subprocess.Popen(["xdg-open", musica],
                                   stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
                
                self.tocando = True
                self.pausado = False
                self.btn_play.configure(text="⏸")
                self.atualizar_status(f"▶ {nome}")
                self.mostrar_musica_atual()
                self.registrar_historico(musica)
            except Exception as e:
                self.atualizar_status(f"❌ {e}")
    
    def _parar_player_anterior(self):
        """Fecha players externos"""
        if sys.platform == "win32":
            try:
                for proc in ['wmplayer.exe', 'Music.UI.exe', 'Groove.exe']:
                    subprocess.run(['taskkill', '/F', '/IM', proc],
                                  capture_output=True, shell=True)
            except:
                pass
    
    def toggle_play(self):
        """Play/Pausa"""
        if not self.playlist_filtrada:
            self.escolher_pasta()
            return
        
        if not self.tocando:
            self.tocar()
        elif self.pausado:
            if PYGAME_OK:
                pygame.mixer.music.unpause()
            self.pausado = False
            self.btn_play.configure(text="⏸")
            self.atualizar_status("▶ Retomado")
        else:
            if PYGAME_OK:
                pygame.mixer.music.pause()
            self.pausado = True
            self.btn_play.configure(text="▶")
            self.atualizar_status("⏸ Pausado")
    
    def parar(self):
        """Para música"""
        if PYGAME_OK:
            try:
                pygame.mixer.music.stop()
            except:
                pass
        
        self._parar_player_anterior()
        self.tocando = False
        self.pausado = False
        self.btn_play.configure(text="▶")
        self.progresso.set(0)
        self.lbl_tempo_atual.configure(text="0:00")
        self.atualizar_status("⏹ Parado")
    
    def proxima(self):
        """Próxima música"""
        if not self.playlist_filtrada:
            return
        
        # Se repetir está ativo, toca a mesma de novo
        if self.repetir and self.tocando:
            self.parar()
            self.after(100, self.tocar)
            return
        
        self._parar_player_anterior()
        self.indice_atual = (self.indice_atual + 1) % len(self.playlist_filtrada)
        self.tocar()
    
    def anterior(self):
        """Música anterior"""
        if not self.playlist_filtrada:
            return
        
        self._parar_player_anterior()
        self.indice_atual = (self.indice_atual - 1) % len(self.playlist_filtrada)
        self.tocar()
    
    def toggle_aleatorio(self):
        """Alterna modo aleatório"""
        self.modo_aleatorio = not self.modo_aleatorio
        
        if self.modo_aleatorio:
            self.btn_aleatorio.configure(
                fg_color=self.tema.ACCENT,
                text_color=self.tema.BG_DARK
            )
            self.atualizar_status("🔀 Modo aleatório ativado")
        else:
            self.btn_aleatorio.configure(
                fg_color=self.tema.BG_LIGHT,
                text_color=self.tema.TEXT
            )
            self.atualizar_status("➡ Modo sequencial ativado")
        
        self.salvar_configuracoes()
    
    def toggle_repetir(self):
        """Alterna modo repetir"""
        self.repetir = not self.repetir
        
        if self.repetir:
            self.btn_repetir.configure(
                fg_color=self.tema.ACCENT,
                text_color=self.tema.BG_DARK
            )
            self.atualizar_status("🔁 Repetir música ativado")
        else:
            self.btn_repetir.configure(
                fg_color=self.tema.BG_LIGHT,
                text_color=self.tema.TEXT
            )
            self.atualizar_status("🔁 Repetir desativado")
    
    def reorganizar(self):
        """Reorganiza playlist"""
        if not self.playlist:
            return
        
        musica_atual = None
        if self.playlist_filtrada and self.tocando:
            musica_atual = self.playlist_filtrada[self.indice_atual]
        
        random.shuffle(self.playlist)
        
        if musica_atual and self.modo_aleatorio:
            self.playlist_filtrada = self.playlist.copy()
            if musica_atual in self.playlist_filtrada:
                idx = self.playlist_filtrada.index(musica_atual)
                self.playlist_filtrada.pop(idx)
                self.playlist_filtrada.insert(0, musica_atual)
                self.indice_atual = 0
        
        self.atualizar_status("🔀 Playlist reorganizada!")
    
    def alterar_volume(self, valor):
        """Altera volume"""
        self.volume = int(valor) / 100
        self.lbl_volume.configure(text=f"{int(valor)}%")
        
        if PYGAME_OK:
            try:
                pygame.mixer.music.set_volume(self.volume)
            except:
                pass
    
    def monitorar_progresso(self):
        """Monitora progresso da música"""
        while self.rodando:
            try:
                if PYGAME_OK and self.tocando and not self.pausado:
                    if not pygame.mixer.music.get_busy():
                        self.after(0, self._musica_terminou)
                    else:
                        pos_ms = pygame.mixer.music.get_pos()
                        if pos_ms >= 0:
                            pos_seg = pos_ms / 1000
                            self.after(0, lambda p=pos_seg: self.atualizar_barra(p))
                time.sleep(0.3)
            except:
                time.sleep(1)
    
    def _musica_terminou(self):
        """Chamado quando música termina"""
        if self.repetir:
            self.tocar()
        else:
            self.proxima()
    
    def atualizar_barra(self, posicao):
        """Atualiza barra de progresso"""
        try:
            # Compensa pausa
            if hasattr(self, '_pausa_offset'):
                posicao += self._pausa_offset
            
            self.lbl_tempo_atual.configure(text=self.formatar_tempo(posicao))
            if self.duracao_atual > 0:
                self.progresso.set(min(1.0, posicao / self.duracao_atual))
        except:
            pass
    
    # ============================================================
    # BUSCA
    # ============================================================
    def filtrar_busca(self, event=None):
        """Filtra playlist pela busca"""
        if not self.playlist:
            return
        
        termo = self.entry_busca.get().strip().lower()
        self.termos_busca = termo
        
        if not termo:
            self.playlist_filtrada = self.playlist.copy()
            self.lbl_busca_info.configure(text="")
        else:
            self.playlist_filtrada = [
                m for m in self.playlist
                if termo in os.path.basename(m).lower()
            ]
            self.lbl_busca_info.configure(
                text=f"Encontradas: {len(self.playlist_filtrada)}"
            )
        
        # Aplica filtro de favoritos
        if self.filtro_favoritos:
            self.playlist_filtrada = [
                m for m in self.playlist_filtrada
                if self.e_favorito(m)
            ]
            self.lbl_busca_info.configure(
                text=f"Favoritas encontradas: {len(self.playlist_filtrada)}"
            )
        
        # Reset índice
        if self.playlist_filtrada:
            if self.tocando and self.playlist_filtrada:
                musica_atual = self.playlist[self.indice_atual] if self.playlist else None
                if musica_atual in self.playlist_filtrada:
                    self.indice_atual = self.playlist_filtrada.index(musica_atual)
                else:
                    self.indice_atual = 0
            else:
                self.indice_atual = 0
            self.mostrar_musica_atual()
        else:
            self.lbl_contador.configure(text="0 / 0")
    
    # ============================================================
    # FAVORITOS
    # ============================================================
    def e_favorito(self, caminho):
        """Verifica se música é favorita"""
        return caminho in self.favoritos
    
    def toggle_favorito_atual(self):
        """Adiciona/remove música atual dos favoritos"""
        if not self.playlist_filtrada:
            return
        
        musica = self.playlist_filtrada[self.indice_atual]
        
        if self.e_favorito(musica):
            self.favoritos.remove(musica)
            self.btn_fav_card.configure(text="♡")
            self.atualizar_status("💔 Removida dos favoritos")
        else:
            self.favoritos.append(musica)
            self.btn_fav_card.configure(text="❤️")
            self.atualizar_status("❤️ Adicionada aos favoritos!")
        
        self.salvar_json(self.favoritos_file, self.favoritos)
        self.atualizar_lista_favoritos()
    
    def atualizar_lista_favoritos(self):
        """Atualiza lista visual de favoritos"""
        # Limpa
        for widget in self.lista_fav.winfo_children():
            widget.destroy()
        
        if not self.favoritos:
            ctk.CTkLabel(
                self.lista_fav,
                text="Nenhuma favorita ainda.\nClique no ♡ para adicionar!",
                font=ctk.CTkFont(size=11),
                text_color=self.tema.TEXT_DIM,
                justify='center'
            ).pack(pady=30)
            self.lbl_fav_contador.configure(text="0 favoritas")
            return
        
        self.lbl_fav_contador.configure(
            text=f"{len(self.favoritos)} favorita(s)"
        )
        
        for i, musica in enumerate(self.favoritos):
            nome = os.path.basename(musica)
            if len(nome) > 35:
                nome = nome[:32] + "..."
            
            btn_frame = ctk.CTkFrame(self.lista_fav, fg_color="transparent", height=32)
            btn_frame.pack(fill='x', pady=1)
            btn_frame.pack_propagate(False)
            
            btn = ctk.CTkButton(
                btn_frame,
                text=f"❤️ {nome}",
                font=ctk.CTkFont(size=10),
                fg_color="transparent",
                text_color=self.tema.TEXT,
                hover_color=self.tema.BG_MEDIUM,
                anchor='w',
                height=30,
                corner_radius=6,
                command=lambda m=musica: self.tocar_favorito(m)
            )
            btn.pack(side='left', fill='x', expand=True)
            
            btn_remover = ctk.CTkButton(
                btn_frame,
                text="✕",
                width=28, height=28,
                font=ctk.CTkFont(size=12),
                fg_color="transparent",
                text_color=self.tema.DANGER,
                hover_color=self.tema.BG_MEDIUM,
                corner_radius=14,
                command=lambda m=musica: self.remover_favorito(m)
            )
            btn_remover.pack(side='right')
    
    def remover_favorito(self, musica):
        """Remove música dos favoritos"""
        if musica in self.favoritos:
            self.favoritos.remove(musica)
            self.salvar_json(self.favoritos_file, self.favoritos)
            self.atualizar_lista_favoritos()
            
            if self.playlist_filtrada and self.indice_atual < len(self.playlist_filtrada):
                if self.playlist_filtrada[self.indice_atual] == musica:
                    self.btn_fav_card.configure(text="♡")
            
            self.atualizar_status("💔 Removida dos favoritos")
    
    def tocar_favorito(self, musica):
        """Toca uma música favorita"""
        if not self.playlist:
            self.mostrar_mensagem("Playlist vazia",
                                 "Abra uma pasta primeiro para carregar as músicas")
            return
        
        if musica in self.playlist:
            self._parar_player_anterior()
            
            # Cria playlist filtrada apenas com esta música
            self.playlist_filtrada = [musica]
            self.indice_atual = 0
            self.entry_busca.delete(0, 'end')
            self.filtro_favoritos = False
            self.tocar()
    
    def toggle_filtro_favoritos(self):
        """Ativa/desativa filtro de favoritos"""
        if not self.playlist:
            self.mostrar_mensagem("Playlist vazia", "Abra uma pasta primeiro")
            return
        
        self.filtro_favoritos = not self.filtro_favoritos
        
        if self.filtro_favoritos:
            self.btn_filtro_fav.configure(
                text="Mostrar todas",
                fg_color=self.tema.DANGER,
                text_color="white"
            )
        else:
            self.btn_filtro_fav.configure(
                text="Mostrar só favoritas",
                fg_color=self.tema.BG_LIGHT,
                text_color=self.tema.TEXT
            )
        
        self.filtrar_busca()
    
    # ============================================================
    # HISTÓRICO E ESTATÍSTICAS
    # ============================================================
    def registrar_historico(self, musica):
        """Registra música tocada no histórico"""
        entrada = {
            'musica': musica,
            'nome': os.path.basename(musica),
            'data': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'timestamp': time.time()
        }
        
        self.historico.append(entrada)
        
        # Limita a 5000 entradas
        if len(self.historico) > 5000:
            self.historico = self.historico[-5000:]
        
        self.salvar_json(self.historico_file, self.historico)
    
    def mostrar_estatisticas(self):
        """Mostra janela de estatísticas"""
        if not self.historico:
            self.mostrar_mensagem("Estatísticas",
                                 "Nenhuma música foi tocada ainda!")
            return
        
        janela = ctk.CTkToplevel(self)
        janela.title("📊 Estatísticas")
        janela.geometry("900x700")
        janela.transient(self)
        
        ctk.CTkLabel(
            janela,
            text="📊  Estatísticas de Uso",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=self.tema.TEXT
        ).pack(pady=15)
        
        # Estatísticas gerais
        total_tocadas = len(self.historico)
        musicas_unicas = len(set(h['musica'] for h in self.historico))
        total_favoritas = len(self.favoritos)
        
        # Tempo total estimado
        tempo_total = 0
        for h in self.historico:
            tempo_total += self.obter_duracao(h['musica'])
        
        horas = tempo_total // 3600
        minutos = (tempo_total % 3600) // 60
        
        # Card de números
        card_numeros = ctk.CTkFrame(janela, corner_radius=15,
                                     fg_color=self.tema.BG_MEDIUM)
        card_numeros.pack(fill='x', padx=20, pady=10)
        
        numeros = [
            ("🎵", "Total Tocadas", str(total_tocadas)),
            ("🎼", "Músicas Únicas", str(musicas_unicas)),
            ("❤️", "Favoritas", str(total_favoritas)),
            ("⏱️", "Tempo Total", f"{horas}h {minutos}min"),
        ]
        
        grid_frame = ctk.CTkFrame(card_numeros, fg_color="transparent")
        grid_frame.pack(fill='x', padx=20, pady=20)
        
        for i, (icone, titulo, valor) in enumerate(numeros):
            col = ctk.CTkFrame(grid_frame, fg_color="transparent")
            col.grid(row=0, column=i, padx=15, sticky='ew')
            grid_frame.grid_columnconfigure(i, weight=1)
            
            ctk.CTkLabel(
                col, text=icone,
                font=ctk.CTkFont(size=28),
                text_color=self.tema.ACCENT
            ).pack()
            
            ctk.CTkLabel(
                col, text=valor,
                font=ctk.CTkFont(size=20, weight="bold"),
                text_color=self.tema.TEXT
            ).pack()
            
            ctk.CTkLabel(
                col, text=titulo,
                font=ctk.CTkFont(size=10),
                text_color=self.tema.TEXT_DIM
            ).pack()
        
        # Top 10 mais tocadas
        frame_top = ctk.CTkFrame(janela, corner_radius=15,
                                  fg_color=self.tema.BG_MEDIUM)
        frame_top.pack(fill='both', expand=True, padx=20, pady=10)
        
        ctk.CTkLabel(
            frame_top,
            text="🏆  Top 10 Músicas Mais Tocadas",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=self.tema.TEXT
        ).pack(anchor='w', padx=20, pady=(15, 10))
        
        # Conta
        contador = Counter(h['musica'] for h in self.historico)
        top10 = contador.most_common(10)
        
        lista_top = ctk.CTkScrollableFrame(
            frame_top,
            fg_color=self.tema.BG_LIGHT,
            corner_radius=10
        )
        lista_top.pack(fill='both', expand=True, padx=20, pady=(0, 15))
        
        for i, (musica, qtd) in enumerate(top10, 1):
            nome = os.path.basename(musica)
            if len(nome) > 50:
                nome = nome[:47] + "..."
            
            medalha = ["🥇", "🥈", "🥉"][i-1] if i <= 3 else f"{i}."
            
            linha = ctk.CTkFrame(lista_top, fg_color="transparent", height=35)
            linha.pack(fill='x', pady=2)
            linha.pack_propagate(False)
            
            ctk.CTkLabel(
                linha, text=f"{medalha} {nome}",
                font=ctk.CTkFont(size=11),
                text_color=self.tema.TEXT,
                anchor='w'
            ).pack(side='left', fill='x', expand=True, padx=10)
            
            ctk.CTkLabel(
                linha, text=f"{qtd}x",
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=self.tema.ACCENT
            ).pack(side='right', padx=10)
        
        # Botão fechar
        ctk.CTkButton(
            janela,
            text="Fechar",
            width=120, height=40,
            font=ctk.CTkFont(size=12),
            fg_color=self.tema.ACCENT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK,
            corner_radius=10,
            command=janela.destroy
        ).pack(pady=15)
        
        # Botão limpar histórico
        ctk.CTkButton(
            janela,
            text="🗑️  Limpar Histórico",
            width=160, height=36,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.DANGER,
            text_color=self.tema.TEXT,
            corner_radius=10,
            command=lambda: self.limpar_historico(janela)
        ).pack(pady=(0, 15))
    
    def limpar_historico(self, janela):
        """Limpa histórico"""
        from tkinter import messagebox
        if messagebox.askyesno("Confirmar", "Apagar todo o histórico?"):
            self.historico = []
            self.salvar_json(self.historico_file, [])
            janela.destroy()
            self.atualizar_status("🗑️ Histórico apagado")
    
    # ============================================================
    # PLAYLIST COMPLETA
    # ============================================================
    def mostrar_playlist(self):
        """Mostra playlist completa"""
        if not self.playlist:
            self.mostrar_mensagem("Playlist", "Nenhuma música carregada")
            return
        
        janela = ctk.CTkToplevel(self)
        janela.title(f"📋 Playlist - {len(self.playlist)} músicas")
        janela.geometry("700x650")
        janela.transient(self)
        
        ctk.CTkLabel(
            janela,
            text=f"📋  Playlist Completa ({len(self.playlist)} músicas)",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=self.tema.TEXT
        ).pack(pady=15)
        
        # Campo de busca interno
        entry = ctk.CTkEntry(
            janela,
            placeholder_text="🔍 Filtrar nesta lista...",
            height=36,
            fg_color=self.tema.BG_LIGHT,
            text_color=self.tema.TEXT
        )
        entry.pack(fill='x', padx=20, pady=(0, 10))
        
        # Frame scrollável
        frame = ctk.CTkScrollableFrame(
            janela,
            fg_color=self.tema.BG_MEDIUM,
            corner_radius=10
        )
        frame.pack(fill='both', expand=True, padx=20, pady=(0, 15))
        
        def atualizar_lista():
            for w in frame.winfo_children():
                w.destroy()
            
            termo = entry.get().strip().lower()
            
            for i, musica in enumerate(self.playlist):
                nome = os.path.basename(musica)
                if termo and termo not in nome.lower():
                    continue
                
                if len(nome) > 60:
                    nome = nome[:57] + "..."
                
                # Verifica se é a atual
                eh_atual = (self.playlist_filtrada and 
                           i < len(self.playlist_filtrada) and
                           musica == self.playlist_filtrada[self.indice_atual])
                
                favorita = self.e_favorito(musica)
                
                if eh_atual:
                    cor = self.tema.ACCENT
                    texto_cor = self.tema.BG_DARK
                    prefixo = "▶ "
                    fonte = ctk.CTkFont(size=12, weight="bold")
                else:
                    cor = "transparent"
                    texto_cor = self.tema.TEXT
                    prefixo = "   "
                    fonte = ctk.CTkFont(size=11)
                
                fav = "❤️ " if favorita else ""
                
                btn = ctk.CTkButton(
                    frame,
                    text=f"{prefixo}{fav}{i+1}. {nome}",
                    font=fonte,
                    fg_color=cor,
                    text_color=texto_cor,
                    hover_color=self.tema.BG_LIGHT,
                    anchor='w',
                    height=32,
                    corner_radius=6,
                    command=lambda idx=i: self.tocar_da_playlist_completa(
                        self.playlist[idx], janela
                    )
                )
                btn.pack(fill='x', pady=1, padx=5)
        
        entry.bind('<KeyRelease>', lambda e: atualizar_lista())
        atualizar_lista()
        
        ctk.CTkButton(
            janela,
            text="Fechar",
            width=120, height=40,
            font=ctk.CTkFont(size=12),
            fg_color=self.tema.ACCENT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK,
            corner_radius=10,
            command=janela.destroy
        ).pack(pady=15)
    
    def tocar_da_playlist_completa(self, musica, janela):
        """Toca música específica"""
        self._parar_player_anterior()
        self.playlist_filtrada = self.playlist.copy()
        self.entry_busca.delete(0, 'end')
        self.filtro_favoritos = False
        self.btn_filtro_fav.configure(
            text="Mostrar só favoritas",
            fg_color=self.tema.BG_LIGHT,
            text_color=self.tema.TEXT
        )
        self.indice_atual = self.playlist_filtrada.index(musica)
        self.tocar()
        janela.destroy()
    
    # ============================================================
    # TEMAS
    # ============================================================
    def mudar_tema(self, nome):
        """Muda o tema da interface"""
        self.tema.aplicar(nome)
        self.atualizar_status(f"🎨 Tema: {nome}")
        self.mostrar_mensagem(
            "Tema alterado",
            f"Tema '{nome}' aplicado!\n\n"
            "Para ver a mudança, feche e reabra o player."
        )
        self.salvar_configuracoes()
    
    # ============================================================
    # SOBRE
    # ============================================================
    def mostrar_sobre(self):
        """Janela sobre"""
        janela = ctk.CTkToplevel(self)
        janela.title("ℹ️ Sobre")
        janela.geometry("520x580")
        janela.transient(self)
        
        ctk.CTkLabel(
            janela, text="🎵",
            font=ctk.CTkFont(size=80),
            text_color=self.tema.ACCENT
        ).pack(pady=(25, 5))
        
        ctk.CTkLabel(
            janela, text="Player de Música Profissional",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self.tema.TEXT
        ).pack()
        
        ctk.CTkLabel(
            janela, text="Versão 5.0 - Completa",
            font=ctk.CTkFont(size=12),
            text_color=self.tema.TEXT_DIM
        ).pack(pady=(5, 15))
        
        modo_p = "✅" if PYGAME_OK else "⚠️"
        modo_m = "✅" if MUTAGEN_OK else "⚠️"
        modo_plt = "✅" if MATPLOTLIB_OK else "⚠️"
        
        texto = f"""
✨ Recursos:

• 🎨 6 temas personalizáveis
• ❤️ Sistema de favoritos
• 🔍 Busca inteligente
• 📊 Estatísticas de uso
• 🔁 Modo repetir
• 🔀 Modo aleatório
• 💾 Configurações salvas
• 📈 Barra de progresso real

🔧 Módulos:
• {modo_p} Pygame
• {modo_m} Mutagen
• {modo_plt} Matplotlib

⌨️  Atalhos:
• Espaço: Play/Pausa
• ← →: Anterior/Próxima
• Ctrl+O: Abrir pasta
• Ctrl+F: Buscar
• Ctrl+R: Repetir
• F1: Ajuda
• Esc: Sair

📚 Bons estudos! 🎶
        """
        
        ctk.CTkLabel(
            janela, text=texto,
            font=ctk.CTkFont(size=12),
            text_color=self.tema.TEXT,
            justify='left'
        ).pack(padx=30, pady=10)
        
        ctk.CTkButton(
            janela, text="Fechar",
            width=120, height=40,
            font=ctk.CTkFont(size=12),
            fg_color=self.tema.ACCENT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK,
            corner_radius=10,
            command=janela.destroy
        ).pack(pady=15)
    
    def mostrar_mensagem(self, titulo, mensagem):
        """Mostra mensagem"""
        from tkinter import messagebox
        messagebox.showinfo(titulo, mensagem)
    
    def ao_fechar(self):
        """Fecha o programa"""
        self.rodando = False
        self.salvar_configuracoes()
        
        if PYGAME_OK:
            try:
                pygame.mixer.music.stop()
                pygame.quit()
            except:
                pass
        
        self._parar_player_anterior()
        self.destroy()


# ============================================================
# MAIN
# ============================================================
def main():
    try:
        app = PlayerPro()
        app.mainloop()
    except Exception as e:
        print(f"Erro: {e}")
        import traceback
        traceback.print_exc()
        input("Enter para sair...")


if __name__ == "__main__":
    main()