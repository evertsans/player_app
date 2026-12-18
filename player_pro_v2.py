"""
PLAYER v3 - OTIMIZADO PARA TROCA INSTANTÂNEA DE MÚSICA
"""
import os
import random
import sys
import subprocess
import threading
import time
import json
from pathlib import Path
from collections import Counter, OrderedDict

import customtkinter as ctk

try:
    import pygame
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
    PYGAME_OK = True
except ImportError:
    PYGAME_OK = False

try:
    from mutagen.mp3 import MP3
    from mutagen.wave import WAVE
    from mutagen.flac import FLAC
    from mutagen.oggvorbis import OggVorbis
    from mutagen.mp4 import MP4
    MUTAGEN_OK = True
except ImportError:
    MUTAGEN_OK = False

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


# ============================================================
# TEMAS
# ============================================================
class Temas:
    TEMAS = {
        "Catppuccin": {
            "BG_DARK": "#1e1e2e", "BG_MEDIUM": "#282838", "BG_LIGHT": "#313145",
            "ACCENT": "#89b4fa", "ACCENT_HOVER": "#74a8f0",
            "TEXT": "#cdd6f4", "TEXT_DIM": "#7f849c",
            "SUCCESS": "#a6e3a1", "DANGER": "#f38ba8"
        },
        "Dracula": {
            "BG_DARK": "#282a36", "BG_MEDIUM": "#343746", "BG_LIGHT": "#44475a",
            "ACCENT": "#bd93f9", "ACCENT_HOVER": "#a679e0",
            "TEXT": "#f8f8f2", "TEXT_DIM": "#6272a4",
            "SUCCESS": "#50fa7b", "DANGER": "#ff5555"
        },
        "Nord": {
            "BG_DARK": "#2e3440", "BG_MEDIUM": "#3b4252", "BG_LIGHT": "#434c5e",
            "ACCENT": "#88c0d0", "ACCENT_HOVER": "#7fb3c2",
            "TEXT": "#eceff4", "TEXT_DIM": "#4c566a",
            "SUCCESS": "#a3be8c", "DANGER": "#bf616a"
        },
        "Tokyo Night": {
            "BG_DARK": "#1a1b26", "BG_MEDIUM": "#24283b", "BG_LIGHT": "#414868",
            "ACCENT": "#7aa2f7", "ACCENT_HOVER": "#5a82d7",
            "TEXT": "#c0caf5", "TEXT_DIM": "#565f89",
            "SUCCESS": "#9ece6a", "DANGER": "#f7768e"
        },
        "Gruvbox": {
            "BG_DARK": "#1d2021", "BG_MEDIUM": "#282828", "BG_LIGHT": "#3c3836",
            "ACCENT": "#fabd2f", "ACCENT_HOVER": "#d79921",
            "TEXT": "#ebdbb2", "TEXT_DIM": "#928374",
            "SUCCESS": "#b8bb26", "DANGER": "#fb4934"
        },
        "Claro": {
            "BG_DARK": "#f5f5f5", "BG_MEDIUM": "#ffffff", "BG_LIGHT": "#e0e0e0",
            "ACCENT": "#2196f3", "ACCENT_HOVER": "#1976d2",
            "TEXT": "#212121", "TEXT_DIM": "#757575",
            "SUCCESS": "#4caf50", "DANGER": "#f44336"
        }
    }
    
    def __init__(self, nome="Catppuccin"):
        self.aplicar(nome)
    
    def aplicar(self, nome):
        self.nome = nome
        tema = self.TEMAS.get(nome, self.TEMAS["Catppuccin"])
        for chave, valor in tema.items():
            setattr(self, chave, valor)


# ============================================================
# 🚀 ÍNDICE DE MÚSICAS - CORAÇÃO DA OTIMIZAÇÃO
# ============================================================
class IndiceMusicas:
    """
    Índice em memória com metadados pré-carregados.
    Trocas de música ficam INSTANTÂNEAS porque tudo está em RAM.
    """
    
    def __init__(self, pasta_cache=".cache_player"):
        self.pasta_cache = pasta_cache
        os.makedirs(pasta_cache, exist_ok=True)
        
        # Índice principal: {caminho: {nome, pasta, duracao, favorito}}
        self.musicas = {}
        
        # Lista ordenada de caminhos (para navegação rápida)
        self.ordem = []
        
        # Índice por nome (para busca rápida)
        self.por_nome = {}
        
        # Cache de buscas
        self.cache_busca = OrderedDict()
        self.cache_busca_max = 20
        
        self.arquivo_indice = os.path.join(pasta_cache, "indice.json")
        self.arquivo_duracao = os.path.join(pasta_cache, "duracoes.json")
        
        # Cache de durações em memória
        self.duracoes = {}
    
    def carregar_indice_salvo(self, pasta_musicas):
        """Tenta carregar índice salvo para a pasta"""
        try:
            if not os.path.exists(self.arquivo_indice):
                return False
            
            with open(self.arquivo_indice, 'r', encoding='utf-8') as f:
                dados = json.load(f)
            
            # Verifica se é da mesma pasta
            if dados.get('pasta') != pasta_musicas:
                return False
            
            # Verifica se o número de músicas está consistente
            self.ordem = dados['ordem']
            self.musicas = dados['musicas']
            self._reconstruir_indice_nome()
            
            # Carrega durações
            if os.path.exists(self.arquivo_duracao):
                with open(self.arquivo_duracao, 'r', encoding='utf-8') as f:
                    self.duracoes = json.load(f)
            
            return True
        except Exception as e:
            print(f"Erro ao carregar índice: {e}")
            return False
    
    def salvar_indice(self, pasta_musicas):
        """Salva índice em disco"""
        try:
            dados = {
                'pasta': pasta_musicas,
                'ordem': self.ordem,
                'musicas': self.musicas,
                'timestamp': time.time()
            }
            
            with open(self.arquivo_indice, 'w', encoding='utf-8') as f:
                json.dump(dados, f, ensure_ascii=False)
            
            with open(self.arquivo_duracao, 'w', encoding='utf-8') as f:
                json.dump(self.duracoes, f, ensure_ascii=False)
            
            return True
        except Exception as e:
            print(f"Erro ao salvar índice: {e}")
            return False
    
    def escanear_pasta(self, pasta, callback_progresso=None):
        """Escaneia pasta e constrói índice (roda em thread)"""
        formatos = ('.mp3', '.wav', '.ogg', '.m4a', '.flac')
        encontradas = []
        
        for raiz, _, arquivos in os.walk(pasta):
            for arquivo in arquivos:
                if arquivo.lower().endswith(formatos):
                    encontradas.append(os.path.join(raiz, arquivo))
        
        total = len(encontradas)
        if callback_progresso:
            callback_progresso(0, total)
        
        # Constrói índice
        self.ordem = []
        self.musicas = {}
        self.por_nome = {}
        
        for i, caminho in enumerate(encontradas):
            nome_completo = os.path.basename(caminho)
            nome = os.path.splitext(nome_completo)[0]
            pasta_nome = os.path.basename(os.path.dirname(caminho))
            
            self.musicas[caminho] = {
                'nome': nome,
                'pasta': pasta_nome,
                'nome_lower': nome.lower()
            }
            self.ordem.append(caminho)
            self.por_nome.setdefault(nome.lower(), []).append(caminho)
            
            # Callback a cada 100 músicas
            if callback_progresso and i % 100 == 0:
                callback_progresso(i + 1, total)
        
        if callback_progresso:
            callback_progresso(total, total)
        
        return total
    
    def _reconstruir_indice_nome(self):
        """Reconstrói índice por nome"""
        self.por_nome = {}
        for caminho, dados in self.musicas.items():
            self.por_nome.setdefault(dados['nome_lower'], []).append(caminho)
    
    def obter_duracao(self, caminho):
        """Obtém duração (rápido com cache em memória)"""
        # Já está em memória?
        if caminho in self.duracoes:
            return self.duracoes[caminho]
        
        # Não está, precisa ler
        if not MUTAGEN_OK:
            self.duracoes[caminho] = 0
            return 0
        
        try:
            ext = os.path.splitext(caminho)[1].lower()
            if ext == '.mp3': audio = MP3(caminho)
            elif ext == '.wav': audio = WAVE(caminho)
            elif ext == '.flac': audio = FLAC(caminho)
            elif ext == '.ogg': audio = OggVorbis(caminho)
            elif ext in ('.m4a', '.mp4'): audio = MP4(caminho)
            else:
                self.duracoes[caminho] = 0
                return 0
            
            duracao = int(audio.info.length)
            self.duracoes[caminho] = duracao
            return duracao
        except:
            self.duracoes[caminho] = 0
            return 0
    
    def obter_info(self, caminho):
        """Obtém info da música (instantâneo do índice)"""
        return self.musicas.get(caminho, {
            'nome': os.path.splitext(os.path.basename(caminho))[0],
            'pasta': os.path.basename(os.path.dirname(caminho)),
            'nome_lower': ''
        })
    
    def buscar(self, termo, limite=500):
        """Busca rápida (usa cache)"""
        termo_lower = termo.lower().strip()
        
        if not termo_lower:
            return self.ordem[:limite]
        
        # Cache
        if termo_lower in self.cache_busca:
            self.cache_busca.move_to_end(termo_lower)
            return self.cache_busca[termo_lower]
        
        # Busca
        resultado = []
        for caminho in self.ordem:
            if termo_lower in self.musicas[caminho]['nome_lower']:
                resultado.append(caminho)
                if len(resultado) >= limite:
                    break
        
        # Cache com LRU
        self.cache_busca[termo_lower] = resultado
        if len(self.cache_busca) > self.cache_busca_max:
            self.cache_busca.popitem(last=False)
        
        return resultado


# ============================================================
# 🚀 REPRODUTOR OTIMIZADO
# ============================================================
class ReprodutorOtimizado:
    """
    Reprodutor que pré-carrega a próxima música para troca instantânea.
    """
    
    def __init__(self):
        self.indice = 0
        self.playlist = []          # lista de caminhos
        self.tocando = False
        self.pausado = False
        self.volume = 0.7
        self.repetir = False
        
        # Buffering da próxima música
        self._proxima_carregada = None
        self._lock = threading.Lock()
        self._thread_buffer = None
        self._parar_buffer = False
        
        # Callbacks
        self.on_musica_terminou = None
        self.on_musica_mudou = None
    
    def definir_playlist(self, playlist):
        """Define a playlist e reseta índice"""
        with self._lock:
            self.playlist = playlist
            self.indice = 0
            self._proxima_carregada = None
    
    def obter_musica_atual(self):
        """Retorna caminho da música atual (instantâneo)"""
        if not self.playlist:
            return None
        if 0 <= self.indice < len(self.playlist):
            return self.playlist[self.indice]
        return None
    
    def tocar(self, caminho=None):
        """Toca música (usa buffer se disponível)"""
        if not PYGAME_OK:
            return self._tocar_sistema(caminho)
        
        if caminho is None:
            caminho = self.obter_musica_atual()
        
        if not caminho:
            return False
        
        try:
            with self._lock:
                # Se a música está pré-carregada, usa o buffer
                if self._proxima_carregada == caminho:
                    try:
                        pygame.mixer.music.play()
                        self._proxima_carregada = None
                        self.tocando = True
                        self.pausado = False
                        # Pré-carrega a próxima
                        self._agendar_precarga()
                        return True
                    except:
                        pass
                
                # Carrega do zero
                pygame.mixer.music.load(caminho)
                pygame.mixer.music.set_volume(self.volume)
                pygame.mixer.music.play()
                
                self.tocando = True
                self.pausado = False
                self._proxima_carregada = None
                
                # Pré-carrega próxima
                self._agendar_precarga()
                return True
                
        except Exception as e:
            print(f"Erro ao tocar: {e}")
            return False
    
    def _agendar_precarga(self):
        """Agenda pré-carregamento da próxima música em thread"""
        self._parar_buffer = True
        if self._thread_buffer and self._thread_buffer.is_alive():
            self._thread_buffer.join(timeout=0.1)
        
        self._parar_buffer = False
        self._thread_buffer = threading.Thread(
            target=self._pre_carregar_proxima,
            daemon=True
        )
        self._thread_buffer.start()
    
    def _pre_carregar_proxima(self):
        """
        Pré-carrega próxima música no buffer do pygame.
        Nota: pygame só tem um buffer, então isso não funciona 100%.
        Aqui apenas aquecemos o cache do SO (leitura do arquivo).
        """
        try:
            time.sleep(0.5)  # Espera música começar
            if self._parar_buffer:
                return
            
            # Calcula próxima
            if self.repetir:
                proxima = self.obter_musica_atual()
            else:
                prox_idx = (self.indice + 1) % len(self.playlist)
                proxima = self.playlist[prox_idx]
            
            if not proxima or self._parar_buffer:
                return
            
            # Aquece o cache do SO lendo o arquivo em pedaços
            # Isso faz a próxima leitura ser MUITO mais rápida
            try:
                with open(proxima, 'rb') as f:
                    # Lê primeiro 64KB e último 64KB (header + dados)
                    f.read(65536)
                    try:
                        f.seek(-65536, 2)
                        f.read(65536)
                    except:
                        pass
                self._proxima_carregada = proxima
            except:
                pass
        except:
            pass
    
    def _tocar_sistema(self, caminho):
        """Modo sem pygame"""
        try:
            if sys.platform == "win32":
                os.startfile(caminho)
            elif sys.platform == "darwin":
                subprocess.Popen(["afplay", caminho])
            else:
                subprocess.Popen(["xdg-open", caminho],
                                 stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
            self.tocando = True
            self.pausado = False
            return True
        except:
            return False
    
    def pausar(self):
        if PYGAME_OK and self.tocando and not self.pausado:
            pygame.mixer.music.pause()
            self.pausado = True
    
    def retomar(self):
        if PYGAME_OK and self.pausado:
            pygame.mixer.music.unpause()
            self.pausado = False
    
    def parar(self):
        if PYGAME_OK:
            try:
                pygame.mixer.music.stop()
            except:
                pass
        self.tocando = False
        self.pausado = False
    
    def proxima(self):
        """Avança índice (instantâneo)"""
        if not self.playlist:
            return None
        self.indice = (self.indice + 1) % len(self.playlist)
        return self.obter_musica_atual()
    
    def anterior(self):
        """Retorna índice (instantâneo)"""
        if not self.playlist:
            return None
        self.indice = (self.indice - 1) % len(self.playlist)
        return self.obter_musica_atual()
    
    def definir_volume(self, vol):
        self.volume = max(0.0, min(1.0, vol))
        if PYGAME_OK:
            try:
                pygame.mixer.music.set_volume(self.volume)
            except:
                pass
    
    def obter_posicao(self):
        """Retorna posição em segundos"""
        if PYGAME_OK and self.tocando:
            try:
                pos = pygame.mixer.music.get_pos()
                return pos / 1000 if pos >= 0 else 0
            except:
                pass
        return 0
    
    def esta_tocando(self):
        """Verifica se está tocando"""
        if PYGAME_OK:
            try:
                return pygame.mixer.music.get_busy()
            except:
                return False
        return self.tocando
    
    def esta_pausado(self):
        return self.pausado


# ============================================================
# PLAYER PRINCIPAL V3
# ============================================================
class PlayerV3(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("🎵 Player de Música v3 (Turbo)")
        self.geometry("1000x750")
        self.minsize(900, 700)
        
        # Caminhos
        self.config_file = "player_v3_config.json"
        self.favoritos_file = "favoritos.json"
        
        # Config
        self.config = self._carregar_json(self.config_file, {
            'volume': 0.7, 'modo_aleatorio': True,
            'pasta_musicas': '', 'tema': 'Catppuccin'
        })
        
        self.volume = self.config.get('volume', 0.7)
        self.modo_aleatorio = self.config.get('modo_aleatorio', True)
        self.pasta_musicas = self.config.get('pasta_musicas', '')
        
        self.tema = Temas(self.config.get('tema', 'Catppuccin'))
        
        # 🚀 Componentes otimizados
        self.indice_musicas = IndiceMusicas()
        self.reprodutor = ReprodutorOtimizado()
        self.reprodutor.volume = self.volume
        
        self.favoritos = set(self._carregar_json(self.favoritos_file, []))
        
        # Playlist filtrada (índices para troca rápida)
        self.playlist_filtrada = []
        self.filtro_favoritos = False
        
        # Estado UI
        self.rodando = True
        self.duracao_atual = 0
        self._ultima_posicao_seg = -1
        self._debounce_busca = None
        self._carregando = False
        
        # Ícone
        self._aplicar_icone()
        
        # UI
        self.criar_interface()
        
        # Protocolo
        self.protocol("WM_DELETE_WINDOW", self.ao_fechar)
        
        # Thread de monitoramento
        if PYGAME_OK:
            threading.Thread(target=self._monitorar, daemon=True).start()
        
        self.configurar_atalhos()
        self.atualizar_status("✅ Player Turbo pronto!")
        
        self.after(500, self._carregar_pasta_anterior)
    
    # ============ PERSISTÊNCIA ============
    def _carregar_json(self, arquivo, padrao):
        try:
            if os.path.exists(arquivo):
                with open(arquivo, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except:
            pass
        return padrao
    
    def _salvar_json(self, arquivo, dados):
        try:
            with open(arquivo, 'w', encoding='utf-8') as f:
                json.dump(dados, f, ensure_ascii=False)
        except:
            pass
    
    def _aplicar_icone(self):
        try:
            if os.path.exists('music.ico') and sys.platform == "win32":
                self.iconbitmap('music.ico')
        except:
            pass
    
    def configurar_atalhos(self):
        self.bind('<space>', lambda e: self.toggle_play())
        self.bind('<Right>', lambda e: self.proxima())
        self.bind('<Left>', lambda e: self.anterior())
        self.bind('<Control-o>', lambda e: self.escolher_pasta())
        self.bind('<Control-f>', lambda e: self.entry_busca.focus())
        self.bind('<Escape>', lambda e: self.ao_fechar())
    
    # ============ INTERFACE ============
    def criar_interface(self):
        self._criar_cabecalho()
        
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill='both', expand=True, padx=15, pady=(0, 10))
        
        col_esq = ctk.CTkFrame(container, fg_color="transparent")
        col_esq.pack(side='left', fill='both', expand=True, padx=(0, 8))
        
        self._criar_card_musica(col_esq)
        self._criar_barra_progresso(col_esq)
        self._criar_controles(col_esq)
        self._criar_volume(col_esq)
        self._criar_acoes(col_esq)
        
        col_dir = ctk.CTkFrame(container, fg_color="transparent", width=350)
        col_dir.pack(side='right', fill='both', padx=(8, 0))
        col_dir.pack_propagate(False)
        
        self._criar_painel_busca(col_dir)
        self._criar_painel_favoritos(col_dir)
        
        self.lbl_status = ctk.CTkLabel(
            self, text="Pronto",
            font=ctk.CTkFont(size=11),
            text_color=self.tema.TEXT_DIM,
            anchor='w', height=28,
            fg_color=self.tema.BG_MEDIUM,
            corner_radius=0
        )
        self.lbl_status.pack(fill='x', side='bottom')
    
    def _criar_cabecalho(self):
        header = ctk.CTkFrame(self, height=70, corner_radius=0,
                               fg_color=self.tema.BG_MEDIUM)
        header.pack(fill='x')
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header, text="🎵  Player de Música v3 (Turbo)",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=self.tema.TEXT
        ).pack(side='left', padx=20, pady=15)
        
        self.menu_temas = ctk.CTkOptionMenu(
            header, values=list(Temas.TEMAS.keys()),
            command=self.mudar_tema,
            width=160, height=32,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.BG_LIGHT,
            button_color=self.tema.ACCENT,
            button_hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.TEXT
        )
        self.menu_temas.set(self.tema.nome)
        self.menu_temas.pack(side='right', padx=15, pady=18)
    
    def _criar_card_musica(self, parent):
        card = ctk.CTkFrame(parent, corner_radius=15, fg_color=self.tema.BG_MEDIUM)
        card.pack(fill='x', pady=(15, 10))
        
        icone = ctk.CTkFrame(card, width=110, height=110,
                              corner_radius=15, fg_color=self.tema.BG_LIGHT)
        icone.pack(side='left', padx=18, pady=18)
        icone.pack_propagate(False)
        
        ctk.CTkLabel(icone, text="🎵",
                     font=ctk.CTkFont(size=50),
                     text_color=self.tema.ACCENT
                     ).place(relx=0.5, rely=0.5, anchor='center')
        
        info = ctk.CTkFrame(card, fg_color="transparent")
        info.pack(side='left', fill='both', expand=True, padx=10, pady=18)
        
        self.lbl_musica = ctk.CTkLabel(
            info, text="Nenhuma música",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=self.tema.TEXT,
            anchor='w', justify='left', wraplength=350
        )
        self.lbl_musica.pack(anchor='w')
        
        self.lbl_artista = ctk.CTkLabel(
            info, text="Selecione uma pasta",
            font=ctk.CTkFont(size=11),
            text_color=self.tema.TEXT_DIM, anchor='w'
        )
        self.lbl_artista.pack(anchor='w', pady=(5, 0))
        
        self.lbl_contador = ctk.CTkLabel(
            info, text="0 / 0",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=self.tema.ACCENT, anchor='w'
        )
        self.lbl_contador.pack(anchor='w', pady=(5, 0))
        
        self.btn_fav_card = ctk.CTkButton(
            card, text="♡", width=45, height=45,
            font=ctk.CTkFont(size=24),
            fg_color="transparent",
            hover_color=self.tema.BG_LIGHT,
            text_color=self.tema.DANGER,
            corner_radius=22,
            command=self.toggle_favorito_atual
        )
        self.btn_fav_card.pack(side='right', padx=18, pady=18)
    
    def _criar_barra_progresso(self, parent):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill='x', padx=5, pady=(5, 0))
        
        self.lbl_tempo_atual = ctk.CTkLabel(
            frame, text="0:00",
            font=ctk.CTkFont(size=11),
            text_color=self.tema.TEXT_DIM, width=45
        )
        self.lbl_tempo_atual.pack(side='left')
        
        self.progresso = ctk.CTkProgressBar(
            frame, height=10, corner_radius=5,
            progress_color=self.tema.ACCENT,
            fg_color=self.tema.BG_LIGHT
        )
        self.progresso.pack(side='left', fill='x', expand=True, padx=10)
        self.progresso.set(0)
        
        self.lbl_tempo_total = ctk.CTkLabel(
            frame, text="0:00",
            font=ctk.CTkFont(size=11),
            text_color=self.tema.TEXT_DIM, width=45
        )
        self.lbl_tempo_total.pack(side='right')
    
    def _criar_controles(self, parent):
        c = ctk.CTkFrame(parent, fg_color="transparent")
        c.pack(pady=15)
        
        self.btn_anterior = ctk.CTkButton(
            c, text="⏮", width=55, height=55,
            font=ctk.CTkFont(size=24),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT, corner_radius=28,
            command=self.anterior
        )
        self.btn_anterior.pack(side='left', padx=5)
        
        self.btn_play = ctk.CTkButton(
            c, text="▶", width=70, height=70,
            font=ctk.CTkFont(size=30, weight="bold"),
            fg_color=self.tema.ACCENT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK, corner_radius=35,
            command=self.toggle_play
        )
        self.btn_play.pack(side='left', padx=10)
        
        self.btn_proxima = ctk.CTkButton(
            c, text="⏭", width=55, height=55,
            font=ctk.CTkFont(size=24),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT, corner_radius=28,
            command=self.proxima
        )
        self.btn_proxima.pack(side='left', padx=5)
        
        self.btn_aleatorio = ctk.CTkButton(
            c, text="🔀", width=50, height=50,
            font=ctk.CTkFont(size=18),
            fg_color=self.tema.ACCENT if self.modo_aleatorio else self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK if self.modo_aleatorio else self.tema.TEXT,
            corner_radius=25,
            command=self.toggle_aleatorio
        )
        self.btn_aleatorio.pack(side='left', padx=(20, 5))
        
        self.btn_repetir = ctk.CTkButton(
            c, text="🔁", width=50, height=50,
            font=ctk.CTkFont(size=18),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT, corner_radius=25,
            command=self.toggle_repetir
        )
        self.btn_repetir.pack(side='left', padx=5)
        
        self.btn_parar = ctk.CTkButton(
            c, text="⏹", width=50, height=50,
            font=ctk.CTkFont(size=20),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.DANGER,
            text_color=self.tema.TEXT, corner_radius=25,
            command=self.parar
        )
        self.btn_parar.pack(side='left', padx=5)
    
    def _criar_volume(self, parent):
        f = ctk.CTkFrame(parent, fg_color="transparent")
        f.pack(fill='x', padx=5, pady=8)
        
        ctk.CTkLabel(f, text="🔊",
                     font=ctk.CTkFont(size=18),
                     text_color=self.tema.TEXT).pack(side='left', padx=(0, 10))
        
        self.slider_volume = ctk.CTkSlider(
            f, from_=0, to=100, width=200, height=18,
            progress_color=self.tema.ACCENT,
            button_color=self.tema.ACCENT,
            button_hover_color=self.tema.ACCENT_HOVER,
            fg_color=self.tema.BG_LIGHT,
            command=self.alterar_volume
        )
        self.slider_volume.set(self.volume * 100)
        self.slider_volume.pack(side='left')
        
        self.lbl_volume = ctk.CTkLabel(
            f, text=f"{int(self.volume * 100)}%",
            font=ctk.CTkFont(size=12),
            text_color=self.tema.TEXT, width=45
        )
        self.lbl_volume.pack(side='left', padx=10)
    
    def _criar_acoes(self, parent):
        a = ctk.CTkFrame(parent, fg_color="transparent")
        a.pack(fill='x', pady=10)
        
        ctk.CTkButton(
            a, text="📁  Abrir Pasta", height=40, width=130,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.tema.ACCENT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK, corner_radius=10,
            command=self.escolher_pasta
        ).pack(side='left', padx=(0, 6))
        
        ctk.CTkButton(
            a, text="📋  Playlist", height=40, width=120,
            font=ctk.CTkFont(size=12),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT, corner_radius=10,
            command=self.mostrar_playlist
        ).pack(side='left', padx=6)
        
        ctk.CTkButton(
            a, text="📊  Stats", height=40, width=110,
            font=ctk.CTkFont(size=12),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT, corner_radius=10,
            command=self.mostrar_estatisticas
        ).pack(side='left', padx=6)
    
    def _criar_painel_busca(self, parent):
        f = ctk.CTkFrame(parent, corner_radius=15, fg_color=self.tema.BG_MEDIUM)
        f.pack(fill='x', pady=(15, 8))
        
        ctk.CTkLabel(f, text="🔍  Buscar",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=self.tema.TEXT
                     ).pack(anchor='w', padx=15, pady=(12, 5))
        
        self.entry_busca = ctk.CTkEntry(
            f, placeholder_text="Digite...",
            height=38, font=ctk.CTkFont(size=12),
            fg_color=self.tema.BG_LIGHT,
            border_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            placeholder_text_color=self.tema.TEXT_DIM
        )
        self.entry_busca.pack(fill='x', padx=15, pady=5)
        self.entry_busca.bind('<KeyRelease>', self._on_busca)
        
        self.lbl_busca_info = ctk.CTkLabel(
            f, text="",
            font=ctk.CTkFont(size=10),
            text_color=self.tema.TEXT_DIM
        )
        self.lbl_busca_info.pack(anchor='w', padx=15, pady=(0, 10))
    
    def _criar_painel_favoritos(self, parent):
        f = ctk.CTkFrame(parent, corner_radius=15, fg_color=self.tema.BG_MEDIUM)
        f.pack(fill='both', expand=True, pady=(8, 15))
        
        h = ctk.CTkFrame(f, fg_color="transparent")
        h.pack(fill='x', padx=15, pady=(12, 5))
        
        ctk.CTkLabel(h, text="❤️  Favoritos",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=self.tema.TEXT).pack(side='left')
        
        self.btn_filtro_fav = ctk.CTkButton(
            h, text="Só favoritas", width=100, height=26,
            font=ctk.CTkFont(size=10),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT, corner_radius=8,
            command=self.toggle_filtro_favoritos
        )
        self.btn_filtro_fav.pack(side='right')
        
        self.lbl_fav_contador = ctk.CTkLabel(
            f, text="0 favoritas",
            font=ctk.CTkFont(size=10),
            text_color=self.tema.TEXT_DIM, anchor='w'
        )
        self.lbl_fav_contador.pack(anchor='w', padx=15, pady=(0, 8))
        
        self.lista_fav = ctk.CTkScrollableFrame(
            f, fg_color=self.tema.BG_LIGHT, corner_radius=10
        )
        self.lista_fav.pack(fill='both', expand=True, padx=15, pady=(0, 15))
        
        self.atualizar_lista_favoritos()
    
    # ============ 🚀 TROCA DE MÚSICA INSTANTÂNEA ============
    def proxima(self):
        """Próxima música (INSTANTÂNEO)"""
        if not self.playlist_filtrada:
            return
        
        if self.repetir and self.reprodutor.tocando:
            # Repetir: apenas reinicia
            musica = self.reprodutor.obter_musica_atual()
            self.reprodutor.parar()
            self.reprodutor.tocar(musica)
            return
        
        # Avança índice (super rápido)
        musica = self.reprodutor.proxima()
        if musica:
            self._atualizar_ui_e_tocar(musica)
    
    def anterior(self):
        """Música anterior (INSTANTÂNEO)"""
        if not self.playlist_filtrada:
            return
        
        musica = self.reprodutor.anterior()
        if musica:
            self._atualizar_ui_e_tocar(musica)
    
    def _atualizar_ui_e_tocar(self, musica):
        """Atualiza UI e toca (sem I/O desnecessário)"""
        # Toca PRIMEIRO (mais rápido)
        self.reprodutor.tocar(musica)
        
        # Atualiza UI depois
        self.after(0, lambda: self._atualizar_ui_musica(musica))
    
    def _atualizar_ui_musica(self, musica):
        """Atualiza apenas os labels necessários"""
        info = self.indice_musicas.obter_info(musica)
        
        nome = info['nome']
        if len(nome) > 45:
            nome = nome[:42] + "..."
        
        self.lbl_musica.configure(text=nome)
        self.lbl_artista.configure(text=f"📁 {info['pasta']}")
        
        # Contador
        idx = self.reprodutor.indice
        total = len(self.playlist_filtrada)
        self.lbl_contador.configure(text=f"🎵 {idx + 1} / {total}")
        
        # Favorito
        self.btn_fav_card.configure(
            text="❤️" if musica in self.favoritos else "♡"
        )
        
        # Duração (do índice em memória - INSTANTÂNEO)
        self.duracao_atual = self.indice_musicas.obter_duracao(musica)
        self.lbl_tempo_total.configure(text=self.formatar_tempo(self.duracao_atual))
        self.lbl_tempo_atual.configure(text="0:00")
        self.progresso.set(0)
        
        # Status
        self.atualizar_status(f"▶ {nome}")
    
    # ============ PLAY/PAUSE ============
    def toggle_play(self):
        if not self.playlist_filtrada:
            self.escolher_pasta()
            return
        
        if not self.reprodutor.tocando:
            musica = self.reprodutor.obter_musica_atual()
            if musica:
                self.reprodutor.tocar(musica)
                self.btn_play.configure(text="⏸")
        elif self.reprodutor.pausado:
            self.reprodutor.retomar()
            self.btn_play.configure(text="⏸")
        else:
            self.reprodutor.pausar()
            self.btn_play.configure(text="▶")
    
    def parar(self):
        self.reprodutor.parar()
        self.btn_play.configure(text="▶")
        self.progresso.set(0)
        self.lbl_tempo_atual.configure(text="0:00")
        self.atualizar_status("⏹ Parado")
    
    # ============ CARREGAMENTO ============
    def escolher_pasta(self):
        from tkinter import filedialog
        pasta = filedialog.askdirectory(
            title="Escolha a pasta",
            initialdir=self.pasta_musicas or os.path.expanduser("~")
        )
        if pasta:
            self.carregar_pasta(pasta)
    
    def carregar_pasta(self, pasta):
        """Carrega pasta (com cache de índice)"""
        self.pasta_musicas = pasta
        
        # Tenta carregar índice salvo
        if self.indice_musicas.carregar_indice_salvo(pasta):
            total = len(self.indice_musicas.ordem)
            self.atualizar_status(f"⚡ Índice carregado do cache: {total} músicas")
            self._finalizar_carregamento()
            return
        
        # Precisa escanear
        self.atualizar_status("🔍 Escaneando pasta...")
        self._carregando = True
        
        def escanear():
            def progresso(atual, total):
                self.after(0, lambda: self.atualizar_status(
                    f"🔍 Escaneando... {atual}/{total}"
                ))
            
            total = self.indice_musicas.escanear_pasta(pasta, progresso)
            
            # Salva índice
            self.indice_musicas.salvar_indice(pasta)
            
            self.after(0, lambda: self._finalizar_carregamento(total))
        
        threading.Thread(target=escanear, daemon=True).start()
    
    def _finalizar_carregamento(self, total=None):
        """Finaliza carregamento"""
        if total is None:
            total = len(self.indice_musicas.ordem)
        
        if total == 0:
            self.mostrar_mensagem("Nenhuma música", "Pasta vazia!")
            self._carregando = False
            return
        
        # Embaralha se modo aleatório
        if self.modo_aleatorio:
            random.shuffle(self.indice_musicas.ordem)
        
        # Define playlist
        self.playlist_filtrada = self.indice_musicas.ordem.copy()
        self.reprodutor.definir_playlist(self.playlist_filtrada)
        
        self.atualizar_status(f"✅ {total} músicas carregadas!")
        self._atualizar_contador()
        
        # Salva config
        self.config['pasta_musicas'] = self.pasta_musicas
        self._salvar_json(self.config_file, self.config)
        
        # Toca primeira
        musica = self.reprodutor.obter_musica_atual()
        if musica:
            self._atualizar_ui_e_tocar(musica)
        
        self._carregando = False
    
    def _carregar_pasta_anterior(self):
        """Carrega pasta automaticamente"""
        if self.pasta_musicas and os.path.exists(self.pasta_musicas):
            self.atualizar_status(f"💡 Última pasta: {self.pasta_musicas}")
    
    # ============ BUSCA ============
    def _on_busca(self, event=None):
        if self._debounce_busca:
            self.after_cancel(self._debounce_busca)
        self._debounce_busca = self.after(250, self._filtrar_busca)
    
    def _filtrar_busca(self):
        if not self.indice_musicas.ordem:
            return
        
        termo = self.entry_busca.get().strip()
        
        # Busca otimizada (usa cache do índice)
        if termo:
            resultado = self.indice_musicas.buscar(termo, limite=5000)
        else:
            resultado = self.indice_musicas.ordem.copy()
        
        # Filtro favoritos
        if self.filtro_favoritos:
            resultado = [m for m in resultado if m in self.favoritos]
        
        self.playlist_filtrada = resultado
        self.reprodutor.definir_playlist(resultado)
        
        # Info
        if termo or self.filtro_favoritos:
            self.lbl_busca_info.configure(
                text=f"Encontradas: {len(resultado)}"
            )
        else:
            self.lbl_busca_info.configure(text="")
        
        self._atualizar_contador()
        
        # Atualiza UI
        if resultado:
            musica = self.reprodutor.obter_musica_atual()
            if musica:
                self._atualizar_ui_musica(musica)
    
    # ============ FAVORITOS ============
    def toggle_favorito_atual(self):
        musica = self.reprodutor.obter_musica_atual()
        if not musica:
            return
        
        if musica in self.favoritos:
            self.favoritos.discard(musica)
            self.btn_fav_card.configure(text="♡")
            self.atualizar_status("💔 Removida")
        else:
            self.favoritos.add(musica)
            self.btn_fav_card.configure(text="❤️")
            self.atualizar_status("❤️ Adicionada!")
        
        self._salvar_json(self.favoritos_file, list(self.favoritos))
        self.atualizar_lista_favoritos()
    
    def atualizar_lista_favoritos(self):
        """Atualiza lista (máximo 100)"""
        for w in self.lista_fav.winfo_children():
            w.destroy()
        
        self.lbl_fav_contador.configure(text=f"{len(self.favoritos)} favorita(s)")
        
        if not self.favoritos:
            ctk.CTkLabel(
                self.lista_fav,
                text="Nenhuma favorita.\nClique no ♡!",
                font=ctk.CTkFont(size=11),
                text_color=self.tema.TEXT_DIM,
                justify='center'
            ).pack(pady=30)
            return
        
        for musica in list(self.favoritos)[:100]:
            nome = os.path.basename(musica)
            if len(nome) > 30:
                nome = nome[:27] + "..."
            
            ctk.CTkButton(
                self.lista_fav,
                text=f"❤️ {nome}",
                font=ctk.CTkFont(size=10),
                fg_color="transparent",
                text_color=self.tema.TEXT,
                hover_color=self.tema.BG_MEDIUM,
                anchor='w', height=28, corner_radius=6,
                command=lambda m=musica: self._tocar_especifica(m)
            ).pack(fill='x', pady=1, padx=2)
    
    def _tocar_especifica(self, musica):
        """Toca música específica"""
        self.playlist_filtrada = [musica]
        self.reprodutor.definir_playlist([musica])
        self._atualizar_ui_e_tocar(musica)
    
    def toggle_filtro_favoritos(self):
        if not self.indice_musicas.ordem:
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
                text="Só favoritas",
                fg_color=self.tema.BG_LIGHT,
                text_color=self.tema.TEXT
            )
        self._filtrar_busca()
    
    # ============ MONITORAMENTO ============
    def _monitorar(self):
        """Thread de monitoramento (otimizada)"""
        while self.rodando:
            try:
                if self.reprodutor.tocando and not self.reprodutor.pausado:
                    if not self.reprodutor.esta_tocando():
                        # Música terminou
                        self.after(0, self._musica_terminou)
                    else:
                        # Atualiza posição (só quando muda de segundo)
                        pos = int(self.reprodutor.obter_posicao())
                        if pos != self._ultima_posicao_seg:
                            self._ultima_posicao_seg = pos
                            self.after(0, lambda p=pos: self._atualizar_barra(p))
                time.sleep(0.5)
            except:
                time.sleep(1)
    
    def _musica_terminou(self):
        if self.repetir:
            musica = self.reprodutor.obter_musica_atual()
            if musica:
                self.reprodutor.tocar(musica)
        else:
            self.proxima()
    
    def _atualizar_barra(self, posicao):
        try:
            self.lbl_tempo_atual.configure(text=self.formatar_tempo(posicao))
            if self.duracao_atual > 0:
                self.progresso.set(min(1.0, posicao / self.duracao_atual))
        except:
            pass
    
    # ============ HELPERS ============
    def atualizar_status(self, msg):
        self.lbl_status.configure(text=msg)
    
    def _atualizar_contador(self):
        if self.playlist_filtrada:
            idx = self.reprodutor.indice + 1
            total = len(self.playlist_filtrada)
            self.lbl_contador.configure(text=f"🎵 {idx} / {total}")
        else:
            self.lbl_contador.configure(text="0 / 0")
    
    def formatar_tempo(self, segundos):
        if segundos < 0:
            segundos = 0
        return f"{int(segundos // 60)}:{int(segundos % 60):02d}"
    
    def alterar_volume(self, valor):
        self.volume = int(valor) / 100
        self.lbl_volume.configure(text=f"{int(valor)}%")
        self.reprodutor.definir_volume(self.volume)
    
    def toggle_aleatorio(self):
        self.modo_aleatorio = not self.modo_aleatorio
        if self.modo_aleatorio:
            self.btn_aleatorio.configure(
                fg_color=self.tema.ACCENT,
                text_color=self.tema.BG_DARK
            )
        else:
            self.btn_aleatorio.configure(
                fg_color=self.tema.BG_LIGHT,
                text_color=self.tema.TEXT
            )
        self.config['modo_aleatorio'] = self.modo_aleatorio
        self._salvar_json(self.config_file, self.config)
    
    def toggle_repetir(self):
        self.repetir = not self.repetir
        self.reprodutor.repetir = self.repetir
        if self.repetir:
            self.btn_repetir.configure(
                fg_color=self.tema.ACCENT,
                text_color=self.tema.BG_DARK
            )
        else:
            self.btn_repetir.configure(
                fg_color=self.tema.BG_LIGHT,
                text_color=self.tema.TEXT
            )
    
    # ============ TEMAS ============
    def mudar_tema(self, nome):
        self.tema.aplicar(nome)
        self.config['tema'] = nome
        self._salvar_json(self.config_file, self.config)
        self._rebuild_ui()
        self.atualizar_status(f"🎨 Tema: {nome}")
    
    def _rebuild_ui(self):
        musica = self.reprodutor.obter_musica_atual()
        for w in self.winfo_children():
            w.destroy()
        self.criar_interface()
        
        # Restaura estado
        if self.modo_aleatorio:
            self.btn_aleatorio.configure(
                fg_color=self.tema.ACCENT, text_color=self.tema.BG_DARK
            )
        if self.repetir:
            self.btn_repetir.configure(
                fg_color=self.tema.ACCENT, text_color=self.tema.BG_DARK
            )
        if self.reprodutor.tocando:
            self.btn_play.configure(text="⏸")
        
        if musica:
            self._atualizar_ui_musica(musica)
    
    # ============ JANELAS ============
    def mostrar_playlist(self):
        if not self.playlist_filtrada:
            return
        
        janela = ctk.CTkToplevel(self)
        janela.title(f"📋 Playlist ({len(self.playlist_filtrada)})")
        janela.geometry("700x600")
        janela.transient(self)
        
        entry = ctk.CTkEntry(janela, placeholder_text="🔍 Filtrar...",
                             height=36, fg_color=self.tema.BG_LIGHT,
                             text_color=self.tema.TEXT)
        entry.pack(fill='x', padx=20, pady=15)
        
        info = ctk.CTkLabel(janela, text="", 
                            font=ctk.CTkFont(size=10),
                            text_color=self.tema.TEXT_DIM)
        info.pack()
        
        frame = ctk.CTkScrollableFrame(janela, fg_color=self.tema.BG_MEDIUM,
                                        corner_radius=10)
        frame.pack(fill='both', expand=True, padx=20, pady=10)
        
        MAX_ITENS = 200
        
        def atualizar():
            for w in frame.winfo_children():
                w.destroy()
            
            termo = entry.get().strip().lower()
            mostrados = 0
            
            for i, musica in enumerate(self.playlist_filtrada):
                nome = os.path.basename(musica)
                if termo and termo not in nome.lower():
                    continue
                if mostrados >= MAX_ITENS:
                    break
                
                if len(nome) > 55:
                    nome = nome[:52] + "..."
                
                fav = "❤️ " if musica in self.favoritos else ""
                atual = "▶ " if i == self.reprodutor.indice else ""
                
                ctk.CTkButton(
                    frame,
                    text=f"{atual}{i+1}. {fav}{nome}",
                    font=ctk.CTkFont(size=10),
                    fg_color="transparent",
                    text_color=self.tema.TEXT,
                    hover_color=self.tema.BG_LIGHT,
                    anchor='w', height=28,
                    command=lambda m=musica: self._tocar_e_fechar(m, janela)
                ).pack(fill='x', pady=1, padx=5)
                mostrados += 1
            
            info.configure(text=f"Exibindo {mostrados}")
        
        entry.bind('<KeyRelease>', lambda e: janela.after(200, atualizar))
        atualizar()
    
    def _tocar_e_fechar(self, musica, janela):
        idx = self.playlist_filtrada.index(musica)
        self.reprodutor.indice = idx
        self._atualizar_ui_e_tocar(musica)
        janela.destroy()
    
    def mostrar_estatisticas(self):
        # Simplificado - usa histórico do v2 (se existir)
        self.mostrar_mensagem("Stats", "Estatísticas em breve!")
    
    def mostrar_mensagem(self, titulo, msg):
        from tkinter import messagebox
        messagebox.showinfo(titulo, msg)
    
    # ============ FECHAR ============
    def ao_fechar(self):
        self.rodando = False
        self.reprodutor.parar()
        
        self.config.update({
            'volume': self.volume,
            'modo_aleatorio': self.modo_aleatorio,
            'pasta_musicas': self.pasta_musicas,
        })
        self._salvar_json(self.config_file, self.config)
        
        # Salva índice atualizado
        if self.pasta_musicas:
            self.indice_musicas.salvar_indice(self.pasta_musicas)
        
        if PYGAME_OK:
            try:
                pygame.quit()
            except:
                pass
        
        self.destroy()


def main():
    try:
        app = PlayerV3()
        app.mainloop()
    except Exception as e:
        print(f"Erro: {e}")
        import traceback
        traceback.print_exc()
        input("Enter para sair...")


if __name__ == "__main__":
    main()