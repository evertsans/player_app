"""
PLAYER DE MÚSICA V3 - TURBO (VLC + Validação + Log + FFprobe)
Análise completa de arquivos de áudio com FFprobe
"""
import os
import random
import sys
import subprocess
import threading
import time
import json
import math
import shutil
from pathlib import Path
from collections import Counter, OrderedDict

import customtkinter as ctk

# ============================================================
# IMPORTAÇÕES OPCIONAIS
# ============================================================
PYGAME_OK = False
PYGAME_VER = "não instalado"
VLC_OK = False
VLC_VER = "não instalado"

try:
    import pygame
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=2048)
    PYGAME_OK = True
    try:
        PYGAME_VER = pygame.version.ver
    except Exception:
        PYGAME_VER = "?"
except Exception as e:
    print(f"Pygame não disponível: {e}")

try:
    import vlc
    VLC_OK = True
    try:
        VLC_VER = vlc.libvlc_get_version()
        if isinstance(VLC_VER, bytes):
            VLC_VER = VLC_VER.decode()
        VLC_VER = str(VLC_VER)
    except Exception:
        VLC_VER = "?"
except ImportError:
    print("python-vlc não instalado")
except Exception as e:
    print(f"VLC com erro: {e}")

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
# DETECÇÃO DO FFPROBE
# ============================================================
def encontrar_ffprobe():
    """Procura o ffprobe no sistema"""
    caminho = shutil.which('ffprobe')
    if caminho:
        return caminho

    locais = [
        r'C:\ffmpeg\bin\ffprobe.exe',
        r'C:\Program Files\ffmpeg\bin\ffprobe.exe',
        r'C:\Program Files (x86)\ffmpeg\bin\ffprobe.exe',
        os.path.expanduser(r'~\ffmpeg\bin\ffprobe.exe'),
        r'C:\ProgramData\chocolatey\bin\ffprobe.exe',
    ]
    for local in locais:
        local = os.path.expandvars(local)
        if os.path.exists(local):
            return local
    return None


FFPROBE_PATH = encontrar_ffprobe()


# ============================================================
# TEMAS
# ============================================================
class Temas:
    TEMAS = {
        "Catppuccin": {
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

    def __init__(self, nome="Catppuccin"):
        self.aplicar(nome)

    def aplicar(self, nome):
        self.nome = nome
        tema = self.TEMAS.get(nome, self.TEMAS["Catppuccin"])
        for chave, valor in tema.items():
            setattr(self, chave, valor)


# ============================================================
# INFO DE ÁUDIO (FFPROBE)
# ============================================================
class InfoAudio:
    """Representa informações extraídas do ffprobe"""
    def __init__(self):
        self.sucesso = False
        self.container = None
        self.codec = None
        self.codec_long = None
        self.sample_rate = 0
        self.canais = 0
        self.bitrate = 0
        self.duracao = 0
        self.erro = None


class FFTools:
    """Wrapper para ffprobe com cache"""
    _cache = {}
    _cache_max = 500

    @staticmethod
    def obter_info(caminho, timeout=10):
        """Obtém info do arquivo via ffprobe (com cache)"""
        # Cache por caminho+tamanho+mtime
        try:
            stat = os.stat(caminho)
            chave = f"{caminho}|{stat.st_size}|{int(stat.st_mtime)}"
        except Exception:
            chave = caminho

        if chave in FFTools._cache:
            return FFTools._cache[chave]

        info = InfoAudio()

        if not FFPROBE_PATH:
            info.erro = "ffprobe não encontrado"
            FFTools._cache[chave] = info
            return info

        try:
            cmd = [
                FFPROBE_PATH, '-v', 'error',
                '-print_format', 'json',
                '-show_format', '-show_streams',
                '-i', caminho
            ]
            proc = subprocess.run(
                cmd, capture_output=True, text=True,
                timeout=timeout, encoding='utf-8', errors='ignore'
            )

            if proc.returncode != 0:
                info.erro = proc.stderr.strip()[:150] or 'Erro desconhecido'
                FFTools._cache[chave] = info
                return info

            dados = json.loads(proc.stdout)
            fmt = dados.get('format', {})
            info.container = fmt.get('format_name', '?')
            info.duracao = float(fmt.get('duration', 0) or 0)
            info.bitrate = int(fmt.get('bit_rate', 0) or 0)

            for stream in dados.get('streams', []):
                if stream.get('codec_type') == 'audio':
                    info.codec = stream.get('codec_name', '?')
                    info.codec_long = stream.get('codec_long_name', '?')
                    info.sample_rate = int(stream.get('sample_rate', 0) or 0)
                    info.canais = int(stream.get('channels', 0) or 0)
                    break

            info.sucesso = True
        except subprocess.TimeoutExpired:
            info.erro = "Timeout"
        except json.JSONDecodeError:
            info.erro = "JSON inválido"
        except Exception as e:
            info.erro = f"{type(e).__name__}: {e}"

        # Limita tamanho do cache
        if len(FFTools._cache) > FFTools._cache_max:
            FFTools._cache.clear()

        FFTools._cache[chave] = info
        return info


# ============================================================
# VALIDADOR DE ARQUIVOS DE ÁUDIO
# ============================================================
class ValidadorAudio:
    ASSINATURAS = {
        b'ID3': 'MP3 (com ID3)',
        b'\xff\xfb': 'MP3', b'\xff\xfa': 'MP3',
        b'\xff\xf3': 'MP3', b'\xff\xf2': 'MP3',
        b'\xff\xf1': 'AAC (ADTS)', b'\xff\xf9': 'AAC (ADTS)',
        b'RIFF': 'WAV',
        b'OggS': 'OGG',
        b'fLaC': 'FLAC',
        b'MAC ': 'APE',
        b'wvpk': 'WavPack',
    }

    @staticmethod
    def validar(caminho):
        """Retorna (status, motivo)"""
        try:
            if not os.path.exists(caminho):
                return 'ERRO', 'Arquivo não existe'

            try:
                tamanho = os.path.getsize(caminho)
                if tamanho < 4096:
                    return 'VAZIO', f'Arquivo muito pequeno ({tamanho} bytes)'
            except Exception as e:
                return 'ERRO', f'Erro ao acessar: {e}'

            ext = os.path.splitext(caminho)[1].lower()
            if ext not in ('.mp3', '.wav', '.ogg', '.m4a', '.flac'):
                return 'FORMATO_ERRADO', f'Extensão não suportada: {ext}'

            with open(caminho, 'rb') as f:
                header = f.read(4096)

            if len(header) < 100:
                return 'VAZIO', 'Arquivo vazio'

            # Assinaturas
            for sig, tipo in ValidadorAudio.ASSINATURAS.items():
                if header.startswith(sig):
                    if sig == b'ID3':
                        if ValidadorAudio._tem_frame_mp3(header):
                            return 'OK', 'MP3 com ID3'
                        else:
                            return 'CORROMPIDO', 'MP3 com ID3 mas sem frame válido'
                    return 'OK', tipo

            if b'ftyp' in header[:32]:
                return 'OK', 'MP4/M4A'

            # DRM
            contagem = Counter(header[:1000])
            qtd_03 = contagem.get(0x03, 0)
            if qtd_03 > 300:
                return 'DRM', f'Arquivo com DRM ({qtd_03} bytes 0x03)'

            # Entropia
            ent = ValidadorAudio._entropia(header[:2000])
            if ent > 7.5:
                return 'DRM', f'Possível criptografia (entropia {ent:.2f})'

            if ext == '.mp3':
                return 'CORROMPIDO', 'Extensão .mp3 mas conteúdo inválido'
            elif ext == '.wav':
                return 'CORROMPIDO', 'Extensão .wav mas conteúdo inválido'
            elif ext == '.flac':
                return 'CORROMPIDO', 'Extensão .flac mas conteúdo inválido'
            elif ext == '.ogg':
                return 'CORROMPIDO', 'Extensão .ogg mas conteúdo inválido'
            elif ext == '.m4a':
                return 'CORROMPIDO', 'Extensão .m4a mas conteúdo inválido'

            return 'FORMATO_ERRADO', 'Formato não reconhecido'

        except Exception as e:
            return 'ERRO', f'{type(e).__name__}: {e}'

    @staticmethod
    def _tem_frame_mp3(data):
        for i in range(len(data) - 1):
            if data[i] == 0xff and data[i+1] in (0xfb, 0xfa, 0xf3, 0xf2):
                return True
        return False

    @staticmethod
    def _entropia(data):
        if not data:
            return 0
        c = Counter(data)
        n = len(data)
        return -sum((v/n) * math.log2(v/n) for v in c.values())


# ============================================================
# LOG DE ERROS
# ============================================================
class LogErros:
    def __init__(self, arquivo="musicas_com_erro.jsonl"):
        self.arquivo = arquivo
        self.entradas = []
        self.lock = threading.Lock()
        self._carregar()

    def _carregar(self):
        try:
            if os.path.exists(self.arquivo):
                with open(self.arquivo, 'r', encoding='utf-8') as f:
                    for linha in f:
                        linha = linha.strip()
                        if linha:
                            try:
                                self.entradas.append(json.loads(linha))
                            except Exception:
                                pass
        except Exception as e:
            print(f"Erro ao carregar log: {e}")

    def registrar(self, caminho, motivo, tipo="FALHA"):
        entrada = {
            'caminho': caminho,
            'nome': os.path.basename(caminho),
            'motivo': str(motivo),
            'tipo': tipo,
            'data': time.strftime('%Y-%m-%d %H:%M:%S'),
            'timestamp': time.time()
        }

        with self.lock:
            for e in reversed(self.entradas[-20:]):
                if e.get('caminho') == caminho and time.time() - e.get('timestamp', 0) < 30:
                    return

            self.entradas.append(entrada)
            print(f"📝 [{tipo}] {entrada['nome']} → {motivo}")

            try:
                with open(self.arquivo, 'a', encoding='utf-8') as f:
                    f.write(json.dumps(entrada, ensure_ascii=False) + '\n')
            except Exception as e:
                print(f"Erro ao salvar log: {e}")

    def total(self):
        return len(self.entradas)

    def unicos(self):
        return len(set(e['caminho'] for e in self.entradas))

    def por_tipo(self):
        c = Counter(e.get('tipo', 'FALHA') for e in self.entradas)
        return dict(c)

    def limpar(self):
        with self.lock:
            self.entradas = []
            try:
                if os.path.exists(self.arquivo):
                    os.remove(self.arquivo)
            except Exception:
                pass

    def exportar_txt(self, arquivo_saida="musicas_com_erro.txt"):
        try:
            with open(arquivo_saida, 'w', encoding='utf-8') as f:
                f.write(f"# Músicas com erro\n")
                f.write(f"# Total: {self.total()} entradas | {self.unicos()} arquivos únicos\n")
                f.write(f"# Gerado em: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("=" * 70 + "\n\n")

                por_tipo = {}
                for e in self.entradas:
                    tipo = e.get('tipo', 'FALHA')
                    por_tipo.setdefault(tipo, []).append(e)

                for tipo, entradas in por_tipo.items():
                    f.write(f"\n{'='*70}\n")
                    f.write(f"TIPO: {tipo} ({len(entradas)} entradas)\n")
                    f.write(f"{'='*70}\n\n")

                    vistos = set()
                    for e in entradas:
                        if e['caminho'] in vistos:
                            continue
                        vistos.add(e['caminho'])
                        f.write(f"📁 {e['nome']}\n")
                        f.write(f"   {e['caminho']}\n")
                        f.write(f"   Motivo: {e['motivo']}\n\n")

            return arquivo_saida
        except Exception as ex:
            print(f"Erro ao exportar: {ex}")
            return None


# ============================================================
# ÍNDICE DE MÚSICAS
# ============================================================
class IndiceMusicas:
    def __init__(self, pasta_cache=".cache_player"):
        self.pasta_cache = pasta_cache
        try:
            os.makedirs(pasta_cache, exist_ok=True)
        except Exception:
            self.pasta_cache = "."

        self.musicas = {}
        self.ordem = []
        self.ordem_valida = []
        self.por_nome = {}
        self.cache_busca = OrderedDict()
        self.cache_busca_max = 20
        self.arquivo_indice = os.path.join(self.pasta_cache, "indice.json")
        self.arquivo_duracao = os.path.join(self.pasta_cache, "duracoes.json")
        self.duracoes = {}
        self.invalidos = {}

    def carregar_indice_salvo(self, pasta_musicas):
        try:
            if not os.path.exists(self.arquivo_indice):
                return False
            with open(self.arquivo_indice, 'r', encoding='utf-8') as f:
                dados = json.load(f)
            if dados.get('pasta') != pasta_musicas:
                return False

            self.ordem = dados.get('ordem', [])
            self.musicas = dados.get('musicas', {})
            self.invalidos = dados.get('invalidos', {})
            self._reconstruir_indice_nome()
            self._reconstruir_ordem_valida()

            if os.path.exists(self.arquivo_duracao):
                with open(self.arquivo_duracao, 'r', encoding='utf-8') as f:
                    self.duracoes = json.load(f)
            return True
        except Exception:
            return False

    def salvar_indice(self, pasta_musicas):
        try:
            dados = {
                'pasta': pasta_musicas,
                'ordem': self.ordem,
                'musicas': self.musicas,
                'invalidos': self.invalidos,
                'timestamp': time.time()
            }
            with open(self.arquivo_indice, 'w', encoding='utf-8') as f:
                json.dump(dados, f, ensure_ascii=False)
            with open(self.arquivo_duracao, 'w', encoding='utf-8') as f:
                json.dump(self.duracoes, f, ensure_ascii=False)
            return True
        except Exception:
            return False

    def escanear_pasta(self, pasta, callback_progresso=None):
        formatos = ('.mp3', '.wav', '.ogg', '.m4a', '.flac')
        encontradas = []
        for raiz, _, arquivos in os.walk(pasta):
            if '_arquivos_com_erro' in raiz:
                continue
            for arquivo in arquivos:
                if arquivo.lower().endswith(formatos):
                    encontradas.append(os.path.join(raiz, arquivo))

        total = len(encontradas)
        if callback_progresso:
            callback_progresso(0, total, 0)

        self.ordem = []
        self.musicas = {}
        self.por_nome = {}
        self.invalidos = {}

        for i, caminho in enumerate(encontradas):
            nome_completo = os.path.basename(caminho)
            nome = os.path.splitext(nome_completo)[0]
            pasta_nome = os.path.basename(os.path.dirname(caminho))

            status, motivo = ValidadorAudio.validar(caminho)

            if status == 'OK':
                self.musicas[caminho] = {
                    'nome': nome,
                    'pasta': pasta_nome,
                    'nome_lower': nome.lower(),
                    'status': 'OK'
                }
                self.ordem.append(caminho)
                self.por_nome.setdefault(nome.lower(), []).append(caminho)
            else:
                self.invalidos[caminho] = {
                    'nome': nome,
                    'motivo': motivo,
                    'tipo': status
                }

            if callback_progresso and i % 50 == 0:
                callback_progresso(i + 1, total, len(self.invalidos))

        self._reconstruir_ordem_valida()

        if callback_progresso:
            callback_progresso(total, total, len(self.invalidos))

        return total, len(self.invalidos)

    def _reconstruir_ordem_valida(self):
        self.ordem_valida = [c for c in self.ordem if c in self.musicas]

    def _reconstruir_indice_nome(self):
        self.por_nome = {}
        for caminho, dados in self.musicas.items():
            nome_lower = dados.get('nome_lower', dados.get('nome', '').lower())
            self.por_nome.setdefault(nome_lower, []).append(caminho)

    def obter_duracao(self, caminho):
        if caminho in self.duracoes:
            return self.duracoes[caminho]
        if not MUTAGEN_OK:
            self.duracoes[caminho] = 0
            return 0
        try:
            ext = os.path.splitext(caminho)[1].lower()
            if ext == '.mp3':
                audio = MP3(caminho)
            elif ext == '.wav':
                audio = WAVE(caminho)
            elif ext == '.flac':
                audio = FLAC(caminho)
            elif ext == '.ogg':
                audio = OggVorbis(caminho)
            elif ext in ('.m4a', '.mp4'):
                audio = MP4(caminho)
            else:
                self.duracoes[caminho] = 0
                return 0
            duracao = int(audio.info.length)
            self.duracoes[caminho] = duracao
            return duracao
        except Exception:
            self.duracoes[caminho] = 0
            return 0

    def obter_info(self, caminho):
        info = self.musicas.get(caminho)
        if info:
            return info
        return {
            'nome': os.path.splitext(os.path.basename(caminho))[0],
            'pasta': os.path.basename(os.path.dirname(caminho)),
            'nome_lower': ''
        }

    def buscar(self, termo, limite=500):
        termo_lower = termo.lower().strip()
        if not termo_lower:
            return self.ordem_valida[:limite]
        if termo_lower in self.cache_busca:
            self.cache_busca.move_to_end(termo_lower)
            return self.cache_busca[termo_lower]
        resultado = []
        for caminho in self.ordem_valida:
            info = self.musicas.get(caminho)
            if info and termo_lower in info.get('nome_lower', ''):
                resultado.append(caminho)
                if len(resultado) >= limite:
                    break
        self.cache_busca[termo_lower] = resultado
        if len(self.cache_busca) > self.cache_busca_max:
            self.cache_busca.popitem(last=False)
        return resultado


# ============================================================
# REPRODUTOR VLC
# ============================================================
class ReprodutorVLC:
    def __init__(self, log_erros=None):
        self.indice = 0
        self.playlist = []
        self.tocando = False
        self.pausado = False
        self.volume = 0.7
        self.repetir = False

        self.log_erros = log_erros

        self.estado_atual = 0
        self.musica_foi_tocada = False
        self.tempo_inicio = 0
        self.ultima_musica = None

        self._lock = threading.Lock()

        if VLC_OK:
            try:
                self.instancia = vlc.Instance('--no-xlib', '--quiet')
                self.player = self.instancia.media_player_new()
                self.player.audio_set_volume(int(self.volume * 100))
            except Exception as e:
                print(f"Erro ao criar player VLC: {e}")
                self.instancia = None
                self.player = None
        else:
            self.instancia = None
            self.player = None

        self.vlc_funcional = VLC_OK and self.player is not None

    def definir_playlist(self, playlist):
        with self._lock:
            self.playlist = list(playlist)
            self.indice = 0

    def obter_musica_atual(self):
        if not self.playlist:
            return None
        if 0 <= self.indice < len(self.playlist):
            return self.playlist[self.indice]
        return None

    def tocar(self, caminho=None):
        if not self.vlc_funcional:
            return self._tocar_sistema(caminho or self.obter_musica_atual())

        if caminho is None:
            caminho = self.obter_musica_atual()

        if not caminho:
            return False

        if not os.path.exists(caminho):
            print(f"❌ Arquivo não existe: {caminho}")
            if self.log_erros:
                self.log_erros.registrar(caminho, "Arquivo não encontrado", "FALHA")
            return False

        try:
            with self._lock:
                self.musica_foi_tocada = False
                self.ultima_musica = caminho
                self.tempo_inicio = time.time()

                media = self.instancia.media_new(caminho)
                self.player.set_media(media)
                self.player.play()
                time.sleep(0.3)

                estado = self.player.get_state()
                if estado == 7:
                    print(f"⚠️ Erro imediato: {os.path.basename(caminho)}")
                    if self.log_erros:
                        self.log_erros.registrar(caminho, "VLC Error", "FALHA")
                    self.tocando = False
                    return False

                self.tocando = True
                self.pausado = False
                self.estado_atual = estado
                return True

        except Exception as e:
            print(f"Erro VLC: {e}")
            if self.log_erros:
                self.log_erros.registrar(caminho, f"Exceção: {e}", "FALHA")
            return self._tocar_sistema(caminho)

    def checar_estado(self):
        if not self.vlc_funcional:
            return 'tocando' if self.tocando else 'parado'
        try:
            estado = self.player.get_state()
            if estado == 3:
                self.musica_foi_tocada = True
                return 'tocando'
            if estado == 4:
                return 'pausado'
            if estado == 6:
                return 'terminou'
            if estado == 7:
                return 'erro'
            if estado in (1, 2):
                if time.time() - self.tempo_inicio > 5 and not self.musica_foi_tocada:
                    return 'erro'
                return 'carregando'
            if estado == 5:
                return 'parado'
            return 'carregando'
        except Exception:
            return 'parado'

    def _tocar_sistema(self, caminho):
        if not caminho:
            return False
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
        except Exception as e:
            print(f"Erro no player do sistema: {e}")
            if self.log_erros:
                self.log_erros.registrar(caminho, f"Player do sistema: {e}", "FALHA")
            return False

    def pausar(self):
        if self.vlc_funcional and self.tocando and not self.pausado:
            try:
                self.player.pause()
                self.pausado = True
            except Exception:
                pass

    def retomar(self):
        if self.vlc_funcional and self.pausado:
            try:
                self.player.play()
                self.pausado = False
            except Exception:
                pass

    def parar(self):
        if self.vlc_funcional:
            try:
                self.player.stop()
            except Exception:
                pass
        self.tocando = False
        self.pausado = False

    def proxima(self):
        if not self.playlist:
            return None
        self.indice = (self.indice + 1) % len(self.playlist)
        return self.obter_musica_atual()

    def anterior(self):
        if not self.playlist:
            return None
        self.indice = (self.indice - 1) % len(self.playlist)
        return self.obter_musica_atual()

    def definir_volume(self, vol):
        self.volume = max(0.0, min(1.0, vol))
        if self.vlc_funcional:
            try:
                self.player.audio_set_volume(int(self.volume * 100))
            except Exception:
                pass

    def obter_posicao(self):
        if self.vlc_funcional and self.tocando:
            try:
                pos_ms = self.player.get_time()
                return pos_ms / 1000 if pos_ms > 0 else 0
            except Exception:
                pass
        return 0

    def limpar(self):
        try:
            if self.player:
                self.player.stop()
                self.player.release()
            if self.instancia:
                self.instancia.release()
        except Exception:
            pass


# ============================================================
# PLAYER PRINCIPAL
# ============================================================
class PlayerV3(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("🎵 Player de Música v3 (VLC + Validação + Análise)")
        self.geometry("1000x750")
        self.minsize(900, 700)

        self.config_file = "player_v3_config.json"
        self.favoritos_file = "favoritos.json"

        self.config = self._carregar_json(self.config_file, {
            'volume': 0.7, 'modo_aleatorio': True,
            'pasta_musicas': '', 'tema': 'Catppuccin'
        })

        self.volume = self.config.get('volume', 0.7)
        self.modo_aleatorio = self.config.get('modo_aleatorio', True)
        self.pasta_musicas = self.config.get('pasta_musicas', '')

        self.tema = Temas(self.config.get('tema', 'Catppuccin'))

        self.indice_musicas = IndiceMusicas()
        self.log_erros = LogErros()
        self.reprodutor = ReprodutorVLC(log_erros=self.log_erros)
        self.reprodutor.definir_volume(self.volume)

        self.favoritos = set(self._carregar_json(self.favoritos_file, []))

        self.playlist_filtrada = []
        self.filtro_favoritos = False

        self.rodando = True
        self.repetir = False
        self.duracao_atual = 0
        self._ultima_posicao_seg = -1
        self._debounce_busca = None
        self._carregando = False

        self._falhas_consecutivas = 0
        self._max_falhas = 5

        self._aplicar_icone()
        self.criar_interface()

        self.protocol("WM_DELETE_WINDOW", self.ao_fechar)

        threading.Thread(target=self._monitorar, daemon=True).start()

        self.configurar_atalhos()

        modo = f"VLC {VLC_VER}" if self.reprodutor.vlc_funcional else "Player do sistema"
        ffprobe_info = "✅" if FFPROBE_PATH else "❌"
        total_erros = self.log_erros.unicos()
        if total_erros > 0:
            self.atualizar_status(
                f"⚠️ {total_erros} arquivo(s) com problema. FFprobe: {ffprobe_info}. Clique em ⚠️ Log."
            )
        else:
            self.atualizar_status(f"✅ Player pronto! FFprobe: {ffprobe_info} ({modo})")

        self.after(500, self._carregar_pasta_anterior)

    # ============ PERSISTÊNCIA ============
    def _carregar_json(self, arquivo, padrao):
        try:
            if os.path.exists(arquivo):
                with open(arquivo, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception:
            pass
        return padrao

    def _salvar_json(self, arquivo, dados):
        try:
            with open(arquivo, 'w', encoding='utf-8') as f:
                json.dump(dados, f, ensure_ascii=False)
        except Exception as e:
            print(f"Erro ao salvar {arquivo}: {e}")

    def _aplicar_icone(self):
        try:
            if os.path.exists('music.ico') and sys.platform == "win32":
                self.iconbitmap('music.ico')
        except Exception:
            pass

    def configurar_atalhos(self):
        self.bind('<space>', lambda e: self.toggle_play())
        self.bind('<Right>', lambda e: self.proxima())
        self.bind('<Left>', lambda e: self.anterior())
        self.bind('<Control-o>', lambda e: self.escolher_pasta())
        self.bind('<Control-f>', lambda e: self.entry_busca.focus())
        self.bind('<Control-e>', lambda e: self.mostrar_log_erros())
        self.bind('<Control-i>', lambda e: self.analisar_musica_atual())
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
            header, text="🎵  Player de Música v3",
            font=ctk.CTkFont(size=18, weight="bold"),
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
            fg_color=self.tema.ACCENT if self.repetir else self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.BG_DARK if self.repetir else self.tema.TEXT,
            corner_radius=25,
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
            a, text="📁  Abrir", height=40, width=100,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=self.tema.ACCENT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK, corner_radius=10,
            command=self.escolher_pasta
        ).pack(side='left', padx=(0, 4))

        ctk.CTkButton(
            a, text="📋  Playlist", height=40, width=100,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT, corner_radius=10,
            command=self.mostrar_playlist
        ).pack(side='left', padx=4)

        ctk.CTkButton(
            a, text="🔬  Analisar", height=40, width=110,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT, corner_radius=10,
            command=self.analisar_musica_atual
        ).pack(side='left', padx=4)

        ctk.CTkButton(
            a, text="📊  Stats", height=40, width=90,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT, corner_radius=10,
            command=self.mostrar_estatisticas
        ).pack(side='left', padx=4)

        total_erros = self.log_erros.unicos()
        texto_btn = f"⚠️  Log ({total_erros})" if total_erros > 0 else "⚠️  Log"

        self.btn_log = ctk.CTkButton(
            a, text=texto_btn, height=40, width=100,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.DANGER if total_erros > 0 else self.tema.BG_LIGHT,
            hover_color=self.tema.DANGER,
            text_color="white" if total_erros > 0 else self.tema.TEXT,
            corner_radius=10,
            command=self.mostrar_log_erros
        )
        self.btn_log.pack(side='left', padx=4)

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

    # ============ TROCA DE MÚSICA ============
    def proxima(self):
        if not self.playlist_filtrada:
            return
        if self.repetir and self.reprodutor.tocando:
            musica = self.reprodutor.obter_musica_atual()
            if musica:
                self.reprodutor.parar()
                self.reprodutor.tocar(musica)
            return
        musica = self.reprodutor.proxima()
        if musica:
            self._atualizar_ui_e_tocar(musica)

    def anterior(self):
        if not self.playlist_filtrada:
            return
        musica = self.reprodutor.anterior()
        if musica:
            self._atualizar_ui_e_tocar(musica)

    def _atualizar_ui_e_tocar(self, musica):
        sucesso = self.reprodutor.tocar(musica)
        self.after(50, lambda: self._atualizar_ui_musica(musica))
        self.after(300, self._atualizar_contador_erros)

    def _atualizar_contador_erros(self):
        try:
            total = self.log_erros.unicos()
            texto = f"⚠️  Log ({total})" if total > 0 else "⚠️  Log"
            self.btn_log.configure(
                text=texto,
                fg_color=self.tema.DANGER if total > 0 else self.tema.BG_LIGHT,
                text_color="white" if total > 0 else self.tema.TEXT
            )
        except Exception:
            pass

    def _atualizar_ui_musica(self, musica):
        info = self.indice_musicas.obter_info(musica)

        nome = info['nome']
        if len(nome) > 45:
            nome = nome[:42] + "..."

        self.lbl_musica.configure(text=nome)
        self.lbl_artista.configure(text=f"📁 {info['pasta']}")

        idx = self.reprodutor.indice
        total = len(self.playlist_filtrada)
        self.lbl_contador.configure(text=f"🎵 {idx + 1} / {total}")

        self.btn_fav_card.configure(
            text="❤️" if musica in self.favoritos else "♡"
        )

        self.duracao_atual = self.indice_musicas.obter_duracao(musica)
        self.lbl_tempo_total.configure(text=self.formatar_tempo(self.duracao_atual))
        self.lbl_tempo_atual.configure(text="0:00")
        self.progresso.set(0)

        self.btn_play.configure(text="⏸")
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
        self.pasta_musicas = pasta

        if self.indice_musicas.carregar_indice_salvo(pasta):
            total = len(self.indice_musicas.ordem_valida)
            invalidos = len(self.indice_musicas.invalidos)
            self.atualizar_status(
                f"⚡ Cache: {total} válidas, {invalidos} inválidas"
            )
            self._finalizar_carregamento()
            return

        self.atualizar_status("🔍 Escaneando e validando arquivos...")
        self._carregando = True

        def escanear():
            def progresso(atual, total, invalidos):
                self.after(0, lambda: self.atualizar_status(
                    f"🔍 Validando... {atual}/{total} ({invalidos} inválidas)"
                ))

            resultado = self.indice_musicas.escanear_pasta(pasta, progresso)
            if isinstance(resultado, tuple):
                total, invalidos = resultado
            else:
                total, invalidos = resultado, 0

            for caminho, info in self.indice_musicas.invalidos.items():
                self.log_erros.registrar(
                    caminho,
                    info['motivo'],
                    info.get('tipo', 'INVÁLIDO')
                )

            self.indice_musicas.salvar_indice(pasta)
            self.after(0, lambda: self._finalizar_carregamento(total, invalidos))

        threading.Thread(target=escanear, daemon=True).start()

    def _finalizar_carregamento(self, total=None, invalidos=0):
        if total is None:
            total = len(self.indice_musicas.ordem_valida)
            invalidos = len(self.indice_musicas.invalidos)

        if total == 0:
            self.mostrar_mensagem(
                "Nenhuma música válida",
                f"Nenhuma música válida encontrada!\n\n"
                f"Total de arquivos inválidos: {invalidos}\n\n"
                f"Verifique o log ⚠️ para mais detalhes."
            )
            self._carregando = False
            return

        if self.modo_aleatorio:
            random.shuffle(self.indice_musicas.ordem_valida)

        self.playlist_filtrada = self.indice_musicas.ordem_valida.copy()
        self.reprodutor.definir_playlist(self.playlist_filtrada)
        self._falhas_consecutivas = 0

        msg = f"✅ {total} músicas válidas"
        if invalidos > 0:
            msg += f" • ⚠️ {invalidos} inválidas"
        self.atualizar_status(msg)
        self._atualizar_contador()
        self._atualizar_contador_erros()

        self.config['pasta_musicas'] = self.pasta_musicas
        self._salvar_json(self.config_file, self.config)

        musica = self.reprodutor.obter_musica_atual()
        if musica:
            self._atualizar_ui_e_tocar(musica)

        self._carregando = False

    def _carregar_pasta_anterior(self):
        if self.pasta_musicas and os.path.exists(self.pasta_musicas):
            self.atualizar_status(f"💡 Última pasta: {self.pasta_musicas}")

    # ============ BUSCA ============
    def _on_busca(self, event=None):
        if self._debounce_busca:
            self.after_cancel(self._debounce_busca)
        self._debounce_busca = self.after(250, self._filtrar_busca)

    def _filtrar_busca(self):
        if not self.indice_musicas.ordem_valida:
            return

        termo = self.entry_busca.get().strip()

        if termo:
            resultado = self.indice_musicas.buscar(termo, limite=5000)
        else:
            resultado = self.indice_musicas.ordem_valida.copy()

        if self.filtro_favoritos:
            resultado = [m for m in resultado if m in self.favoritos]

        self.playlist_filtrada = resultado
        self.reprodutor.definir_playlist(resultado)

        if termo or self.filtro_favoritos:
            self.lbl_busca_info.configure(text=f"Encontradas: {len(resultado)}")
        else:
            self.lbl_busca_info.configure(text="")

        self._atualizar_contador()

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
        self.playlist_filtrada = [musica]
        self.reprodutor.definir_playlist([musica])
        self._atualizar_ui_e_tocar(musica)

    def toggle_filtro_favoritos(self):
        if not self.indice_musicas.ordem_valida:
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
        while self.rodando:
            try:
                if self.reprodutor.tocando and not self.reprodutor.pausado:
                    estado = self.reprodutor.checar_estado()

                    if estado == 'terminou':
                        self._falhas_consecutivas = 0
                        self.after(0, self._musica_terminou)
                    elif estado == 'erro':
                        self.after(0, self._musica_falhou)
                    elif estado == 'tocando':
                        self._falhas_consecutivas = 0
                        pos = int(self.reprodutor.obter_posicao())
                        if pos != self._ultima_posicao_seg:
                            self._ultima_posicao_seg = pos
                            self.after(0, lambda p=pos: self._atualizar_barra(p))

                time.sleep(0.5)
            except Exception as e:
                print(f"Erro no monitor: {e}")
                time.sleep(1)

    def _musica_terminou(self):
        if self.repetir:
            musica = self.reprodutor.obter_musica_atual()
            if musica:
                self.reprodutor.tocar(musica)
        else:
            self.proxima()

    def _musica_falhou(self):
        musica = self.reprodutor.obter_musica_atual()
        if not musica:
            return

        self.log_erros.registrar(musica, "Falha na reprodução", "FALHA")
        self._atualizar_contador_erros()

        self._falhas_consecutivas += 1
        print(f"⚠️ Falha #{self._falhas_consecutivas}: {os.path.basename(musica)}")

        if self._falhas_consecutivas >= self._max_falhas:
            print(f"🚨 {self._max_falhas} falhas consecutivas! Pausando...")
            self.atualizar_status(
                f"🚨 {self._max_falhas} falhas seguidas. Verifique o Log"
            )
            self.reprodutor.parar()
            self.btn_play.configure(text="▶")
            self._falhas_consecutivas = 0
            return

        self.after(300, self.proxima)

    def _atualizar_barra(self, posicao):
        try:
            self.lbl_tempo_atual.configure(text=self.formatar_tempo(posicao))
            if self.duracao_atual > 0:
                self.progresso.set(min(1.0, posicao / self.duracao_atual))
        except Exception:
            pass

    # ============ HELPERS ============
    def atualizar_status(self, msg):
        try:
            self.lbl_status.configure(text=msg)
        except Exception:
            pass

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
            self.atualizar_status("🔁 Repetir ativado")
        else:
            self.btn_repetir.configure(
                fg_color=self.tema.BG_LIGHT,
                text_color=self.tema.TEXT
            )
            self.atualizar_status("🔁 Repetir desativado")

    # ============ TEMAS ============
    def mudar_tema(self, nome):
        self.tema.aplicar(nome)
        self.config['tema'] = nome
        self._salvar_json(self.config_file, self.config)
        self._rebuild_ui()
        self.atualizar_status(f"🎨 Tema: {nome}")

    def _rebuild_ui(self):
        musica = self.reprodutor.obter_musica_atual()
        estava_tocando = self.reprodutor.tocando

        for w in self.winfo_children():
            w.destroy()
        self.criar_interface()

        if self.modo_aleatorio:
            self.btn_aleatorio.configure(
                fg_color=self.tema.ACCENT, text_color=self.tema.BG_DARK
            )
        if self.repetir:
            self.btn_repetir.configure(
                fg_color=self.tema.ACCENT, text_color=self.tema.BG_DARK
            )
        if estava_tocando and not self.reprodutor.pausado:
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
        try:
            idx = self.playlist_filtrada.index(musica)
            self.reprodutor.indice = idx
            self._atualizar_ui_e_tocar(musica)
        except ValueError:
            pass
        janela.destroy()

    # ============ ANÁLISE DA MÚSICA ATUAL ============
    def analisar_musica_atual(self):
        """Analisa a música atual com ffprobe + binário e mostra janela"""
        musica = self.reprodutor.obter_musica_atual()
        if not musica:
            self.mostrar_mensagem("Análise", "Nenhuma música selecionada")
            return

        self.atualizar_status("🔬 Analisando...")

        def analisar():
            # Info do ffprobe (com cache)
            info = FFTools.obter_info(musica)

            # Análise binária
            try:
                with open(musica, 'rb') as f:
                    header = f.read(4096)
            except Exception:
                header = b''

            # Assinatura
            assinaturas = {
                b'ID3': 'MP3 (com ID3)',
                b'\xff\xfb': 'MP3', b'\xff\xfa': 'MP3',
                b'\xff\xf3': 'MP3', b'\xff\xf2': 'MP3',
                b'RIFF': 'WAV', b'OggS': 'OGG', b'fLaC': 'FLAC',
            }
            assinatura = 'Desconhecida'
            for sig, tipo in assinaturas.items():
                if header.startswith(sig):
                    assinatura = tipo
                    break
            if b'ftyp' in header[:32]:
                assinatura = 'MP4/M4A'

            # Extensão, tamanho
            ext = os.path.splitext(musica)[1].lower()
            try:
                tamanho_mb = os.path.getsize(musica) / (1024 * 1024)
            except Exception:
                tamanho_mb = 0

            # Entropia
            contagem = Counter(header)
            n = len(header)
            if n > 0:
                ent = -sum((v/n) * math.log2(v/n) for v in contagem.values())
            else:
                ent = 0

            # % de bytes 0x03
            pct_03 = (contagem.get(0x03, 0) / min(len(header), 1000)) * 100 if header else 0

            self.after(0, lambda: self._mostrar_janela_analise(
                musica, info, assinatura, ext, tamanho_mb, ent, pct_03
            ))

        threading.Thread(target=analisar, daemon=True).start()

    def _mostrar_janela_analise(self, caminho, info, assinatura, ext,
                                  tamanho_mb, entropia, pct_03):
        """Mostra janela com análise detalhada"""
        self.atualizar_status("✅ Análise concluída")

        janela = ctk.CTkToplevel(self)
        janela.title("🔬 Análise Detalhada")
        janela.geometry("750x720")
        janela.transient(self)

        # Header
        header = ctk.CTkFrame(janela, fg_color=self.tema.BG_MEDIUM, height=80)
        header.pack(fill='x')
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text="🔬  Análise do Arquivo",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=self.tema.TEXT
        ).pack(pady=(15, 0))

        nome = os.path.basename(caminho)
        if len(nome) > 60:
            nome = nome[:57] + "..."
        ctk.CTkLabel(
            header,
            text=nome,
            font=ctk.CTkFont(size=11),
            text_color=self.tema.TEXT_DIM
        ).pack()

        # Frame scrollável
        frame = ctk.CTkScrollableFrame(
            janela, fg_color=self.tema.BG_MEDIUM, corner_radius=10
        )
        frame.pack(fill='both', expand=True, padx=15, pady=10)

        def add_secao(titulo):
            ctk.CTkLabel(
                frame, text=titulo,
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=self.tema.ACCENT,
                anchor='w'
            ).pack(anchor='w', padx=15, pady=(15, 5))

        def add_linha(label, valor, cor=None):
            linha = ctk.CTkFrame(frame, fg_color="transparent")
            linha.pack(fill='x', padx=20, pady=2)

            ctk.CTkLabel(
                linha, text=label,
                font=ctk.CTkFont(size=11),
                text_color=self.tema.TEXT_DIM,
                anchor='w', width=180
            ).pack(side='left')

            ctk.CTkLabel(
                linha, text=str(valor),
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=cor or self.tema.TEXT,
                anchor='w', justify='left',
                wraplength=480
            ).pack(side='left')

        # ========== ARQUIVO ==========
        add_secao("📁 ARQUIVO")
        add_linha("Nome:", nome)
        add_linha("Extensão:", ext)
        add_linha("Tamanho:", f"{tamanho_mb:.2f} MB")
        add_linha("Caminho:", caminho[:80] + ('...' if len(caminho) > 80 else ''))

        # ========== ANÁLISE BINÁRIA ==========
        add_secao("🔍 ANÁLISE BINÁRIA")
        add_linha("Assinatura:", assinatura)

        cor_ent = self.tema.SUCCESS if entropia < 6 else (
            self.tema.WARNING if entropia < 7.5 else self.tema.DANGER
        )
        add_linha("Entropia:", f"{entropia:.2f} bits/byte", cor_ent)

        cor_03 = self.tema.SUCCESS if pct_03 < 10 else (
            self.tema.WARNING if pct_03 < 30 else self.tema.DANGER
        )
        add_linha("% de bytes 0x03:", f"{pct_03:.1f}%", cor_03)

        # ========== FFPROBE ==========
        add_secao("📊 FFPROBE")

        if info.sucesso:
            add_linha("Container:", info.container, self.tema.SUCCESS)
            add_linha("Codec:", info.codec, self.tema.SUCCESS)
            add_linha("Codec (longo):", info.codec_long or '?')
            add_linha("Sample rate:", f"{info.sample_rate} Hz")
            add_linha("Canais:", info.canais)
            if info.duracao > 0:
                add_linha("Duração:", self.formatar_tempo(info.duracao))
            if info.bitrate > 0:
                add_linha("Bitrate:", f"{info.bitrate:,} bps")
        else:
            add_linha("Status:", "❌ Falhou", self.tema.DANGER)
            add_linha("Erro:", info.erro or 'Desconhecido', self.tema.DANGER)

        # ========== DIAGNÓSTICO ==========
        add_secao("💡 DIAGNÓSTICO")

        problemas = []

        if pct_03 > 30:
            problemas.append(("🔒 DRM detectado",
                             f"Padrão de bytes 0x03 muito alto ({pct_03:.1f}%)",
                             self.tema.DANGER))

        if entropia > 7.5:
            problemas.append(("🔒 Alta entropia",
                             f"Arquivo pode estar criptografado ({entropia:.2f})",
                             self.tema.DANGER))

        if not info.sucesso:
            problemas.append(("💥 ffprobe falhou",
                             f"{info.erro}",
                             self.tema.DANGER))

        if ext == '.mp3' and assinatura == 'Desconhecida':
            problemas.append(("❓ Extensão .mp3 mas assinatura desconhecida",
                             "Pode não ser um MP3 válido",
                             self.tema.WARNING))

        if info.sucesso and info.codec:
            codecs_raros = {'wmav1', 'wmav2', 'wmapro', 'ac3', 'dts',
                            'atrac3', 'atrac3p', 'cook', 'qdm2'}
            if info.codec.lower() in codecs_raros:
                problemas.append((f"⚠️ Codec incomum: {info.codec}",
                                 "Pode não tocar em players simples",
                                 self.tema.WARNING))

        if not problemas:
            box_ok = ctk.CTkFrame(frame, fg_color=self.tema.SUCCESS, corner_radius=10)
            box_ok.pack(fill='x', padx=15, pady=10)

            ctk.CTkLabel(
                box_ok,
                text="✅  Arquivo OK",
                font=ctk.CTkFont(size=14, weight="bold"),
                text_color="#1e1e2e"
            ).pack(pady=10)

            ctk.CTkLabel(
                box_ok,
                text="Estrutura válida e codec suportado",
                font=ctk.CTkFont(size=10),
                text_color="#1e1e2e"
            ).pack(pady=(0, 10))
        else:
            for titulo, detalhe, cor in problemas:
                box = ctk.CTkFrame(frame, fg_color=cor, corner_radius=8)
                box.pack(fill='x', padx=15, pady=5)

                ctk.CTkLabel(
                    box, text=titulo,
                    font=ctk.CTkFont(size=12, weight="bold"),
                    text_color="white"
                ).pack(anchor='w', padx=15, pady=(10, 2))

                ctk.CTkLabel(
                    box, text=detalhe,
                    font=ctk.CTkFont(size=10),
                    text_color="white"
                ).pack(anchor='w', padx=15, pady=(0, 10))

        # ========== BOTÕES ==========
        rodape = ctk.CTkFrame(janela, fg_color="transparent")
        rodape.pack(fill='x', padx=15, pady=10)

        ctk.CTkButton(
            rodape, text="📋  Copiar Relatório",
            width=170, height=36,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.ACCENT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK,
            corner_radius=8,
            command=lambda: self._copiar_relatorio(
                caminho, assinatura, ext, tamanho_mb, entropia, pct_03, info
            )
        ).pack(side='left', padx=5)

        ctk.CTkButton(
            rodape, text="Fechar",
            width=100, height=36,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            corner_radius=8,
            command=janela.destroy
        ).pack(side='right', padx=5)

    def _copiar_relatorio(self, caminho, assinatura, ext, tamanho_mb,
                          entropia, pct_03, info):
        """Copia relatório para a área de transferência"""
        linhas = [
            "=== ANÁLISE DE ARQUIVO ===",
            f"Nome: {os.path.basename(caminho)}",
            f"Caminho: {caminho}",
            f"Tamanho: {tamanho_mb:.2f} MB",
            "",
            "=== ANÁLISE BINÁRIA ===",
            f"Assinatura: {assinatura}",
            f"Extensão: {ext}",
            f"Entropia: {entropia:.2f} bits/byte",
            f"Bytes 0x03: {pct_03:.1f}%",
            "",
            "=== FFPROBE ===",
        ]

        if info.sucesso:
            linhas.extend([
                f"Container: {info.container}",
                f"Codec: {info.codec} ({info.codec_long})",
                f"Sample rate: {info.sample_rate} Hz",
                f"Canais: {info.canais}",
                f"Duração: {self.formatar_tempo(info.duracao)}",
                f"Bitrate: {info.bitrate:,} bps",
            ])
        else:
            linhas.append(f"ERRO: {info.erro}")

        relatorio = "\n".join(linhas)

        self.clipboard_clear()
        self.clipboard_append(relatorio)
        self.atualizar_status("📋 Relatório copiado!")

    # ============ JANELA DE LOG ============
    def mostrar_log_erros(self):
        total = self.log_erros.total()
        unicos = self.log_erros.unicos()

        if total == 0:
            self.mostrar_mensagem(
                "Sem problemas",
                "🎉 Nenhuma música com problema!\n\n"
                "Todos os arquivos foram validados com sucesso."
            )
            return

        janela = ctk.CTkToplevel(self)
        janela.title(f"⚠️ Arquivos com Problema ({unicos})")
        janela.geometry("850x650")
        janela.transient(self)

        header = ctk.CTkFrame(janela, fg_color=self.tema.BG_MEDIUM, height=100)
        header.pack(fill='x')
        header.pack_propagate(False)

        ctk.CTkLabel(
            header,
            text=f"⚠️  {unicos} arquivo(s) com problema",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=self.tema.DANGER
        ).pack(pady=(15, 0))

        por_tipo = self.log_erros.por_tipo()
        tipos_str = " • ".join([f"{t}: {c}" for t, c in por_tipo.items()])
        ctk.CTkLabel(
            header,
            text=tipos_str,
            font=ctk.CTkFont(size=10),
            text_color=self.tema.TEXT_DIM
        ).pack(pady=(0, 10))

        frame = ctk.CTkScrollableFrame(
            janela, fg_color=self.tema.BG_MEDIUM, corner_radius=10
        )
        frame.pack(fill='both', expand=True, padx=15, pady=10)

        vistos = set()
        for entrada in self.log_erros.entradas:
            caminho = entrada['caminho']
            if caminho in vistos:
                continue
            vistos.add(caminho)

            card = ctk.CTkFrame(frame, corner_radius=8, fg_color=self.tema.BG_LIGHT)
            card.pack(fill='x', pady=3, padx=5)

            nome = entrada['nome']
            if len(nome) > 60:
                nome = nome[:57] + "..."

            tipo = entrada.get('tipo', 'FALHA')
            cor_tipo = {
                'DRM': self.tema.WARNING,
                'CORROMPIDO': self.tema.DANGER,
                'VAZIO': self.tema.TEXT_DIM,
                'FORMATO_ERRADO': self.tema.WARNING,
                'FALHA': self.tema.DANGER,
                'ERRO': self.tema.DANGER,
            }.get(tipo, self.tema.TEXT)

            ctk.CTkLabel(
                card,
                text=f"🎵 {nome}",
                font=ctk.CTkFont(size=12, weight="bold"),
                text_color=self.tema.TEXT,
                anchor='w'
            ).pack(anchor='w', padx=10, pady=(8, 2))

            ctk.CTkLabel(
                card,
                text=f"[{tipo}] {entrada['motivo']}",
                font=ctk.CTkFont(size=10),
                text_color=cor_tipo,
                anchor='w'
            ).pack(anchor='w', padx=10)

            caminho_curto = caminho
            if len(caminho_curto) > 75:
                caminho_curto = "..." + caminho_curto[-72:]

            ctk.CTkLabel(
                card,
                text=f"📁 {caminho_curto}",
                font=ctk.CTkFont(size=9),
                text_color=self.tema.TEXT_DIM,
                anchor='w'
            ).pack(anchor='w', padx=10, pady=(2, 8))

        rodape = ctk.CTkFrame(janela, fg_color="transparent")
        rodape.pack(fill='x', padx=15, pady=10)

        ctk.CTkButton(
            rodape, text="📄  Exportar TXT",
            width=140, height=36,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.ACCENT,
            hover_color=self.tema.ACCENT_HOVER,
            text_color=self.tema.BG_DARK,
            corner_radius=8,
            command=self._exportar_log_txt
        ).pack(side='left', padx=5)

        ctk.CTkButton(
            rodape, text="📂  Abrir Pasta",
            width=140, height=36,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            corner_radius=8,
            command=self._abrir_pasta_log
        ).pack(side='left', padx=5)

        ctk.CTkButton(
            rodape, text="Fechar",
            width=100, height=36,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.ACCENT,
            text_color=self.tema.TEXT,
            corner_radius=8,
            command=janela.destroy
        ).pack(side='right', padx=5)

        ctk.CTkButton(
            rodape, text="🗑️  Limpar",
            width=110, height=36,
            font=ctk.CTkFont(size=11),
            fg_color=self.tema.BG_LIGHT,
            hover_color=self.tema.DANGER,
            text_color=self.tema.TEXT,
            corner_radius=8,
            command=lambda: self._limpar_log(janela)
        ).pack(side='right', padx=5)

    def _exportar_log_txt(self):
        arquivo = self.log_erros.exportar_txt()
        if arquivo:
            self.mostrar_mensagem(
                "Log exportado",
                f"✅ Log exportado com sucesso!\n\n"
                f"Arquivo: {arquivo}\n"
                f"Local: {os.path.abspath(arquivo)}"
            )

    def _abrir_pasta_log(self):
        try:
            pasta = os.path.abspath(".")
            if sys.platform == "win32":
                os.startfile(pasta)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", pasta])
            else:
                subprocess.Popen(["xdg-open", pasta])
        except Exception as e:
            print(f"Erro: {e}")

    def _limpar_log(self, janela):
        from tkinter import messagebox
        if messagebox.askyesno("Confirmar", "Apagar todo o log?"):
            self.log_erros.limpar()
            janela.destroy()
            self._atualizar_contador_erros()
            self.atualizar_status("🗑️ Log limpo")

    # ============ ESTATÍSTICAS ============
    def mostrar_estatisticas(self):
        modo = f"VLC {VLC_VER}" if self.reprodutor.vlc_funcional else "Player do sistema"
        total_validas = len(self.indice_musicas.ordem_valida)
        total_invalidas = len(self.indice_musicas.invalidos)
        ffprobe_info = FFPROBE_PATH if FFPROBE_PATH else "❌ não encontrado"

        self.mostrar_mensagem(
            "Estatísticas",
            f"🎵 Player v3 (VLC + Validação + Análise)\n\n"
            f"Músicas válidas: {total_validas}\n"
            f"Músicas inválidas: {total_invalidas}\n"
            f"Playlist atual: {len(self.playlist_filtrada)}\n"
            f"Favoritas: {len(self.favoritos)}\n\n"
            f"Total no log: {self.log_erros.unicos()}\n\n"
            f"Modo de reprodução: {modo}\n"
            f"FFprobe: {ffprobe_info}\n"
            f"mutagen: {'✅' if MUTAGEN_OK else '❌'}"
        )

    def mostrar_mensagem(self, titulo, msg):
        from tkinter import messagebox
        messagebox.showinfo(titulo, msg)

    # ============ FECHAR ============
    def ao_fechar(self):
        self.rodando = False
        try:
            self.reprodutor.parar()
            self.reprodutor.limpar()
        except Exception:
            pass

        self.config.update({
            'volume': self.volume,
            'modo_aleatorio': self.modo_aleatorio,
            'pasta_musicas': self.pasta_musicas,
        })
        self._salvar_json(self.config_file, self.config)

        if self.pasta_musicas:
            try:
                self.indice_musicas.salvar_indice(self.pasta_musicas)
            except Exception:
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