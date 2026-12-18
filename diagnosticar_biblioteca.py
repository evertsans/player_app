"""
Diagnostica a biblioteca de músicas identificando arquivos inválidos.
Gera um relatório TXT com todos os problemas encontrados.
"""
import os
import sys
from pathlib import Path
from collections import Counter

def verificar_arquivo(caminho):
    """
    Retorna: (status, motivo)
    status: 'OK', 'DRM', 'CORROMPIDO', 'VAZIO', 'FORMATO_ERRADO'
    """
    try:
        tamanho = os.path.getsize(caminho)
        if tamanho < 1024:
            return 'VAZIO', f'Arquivo muito pequeno ({tamanho} bytes)'
        
        with open(caminho, 'rb') as f:
            header = f.read(4096)
        
        # Verifica assinaturas válidas
        if header[:3] == b'ID3':
            # É MP3 com tag ID3 - verifica se tem frame depois
            if b'\xff\xfb' in header or b'\xff\xfa' in header or b'\xff\xf3' in header:
                return 'OK', 'MP3 com ID3'
            else:
                return 'CORROMPIDO', 'MP3 com ID3 mas sem frame válido'
        
        if header[:2] in (b'\xff\xfb', b'\xff\xfa', b'\xff\xf3', b'\xff\xf2'):
            return 'OK', 'MP3 sem ID3'
        
        if header[:4] == b'RIFF':
            return 'OK', 'WAV'
        
        if header[:4] == b'OggS':
            return 'OK', 'OGG'
        
        if header[:4] == b'fLaC':
            return 'OK', 'FLAC'
        
        if b'ftyp' in header[:32]:
            return 'OK', 'MP4/M4A'
        
        # DRM: padrão xx 03 xx 03 muito frequente
        from collections import Counter
        contagem = Counter(header[:1000])
        if contagem.get(0x03, 0) > 200:
            return 'DRM', 'Arquivo com DRM (protegido)'
        
        # Verifica se tem alta entropia (criptografado)
        import math
        def entropia(data):
            if not data: return 0
            c = Counter(data)
            n = len(data)
            return -sum((v/n) * math.log2(v/n) for v in c.values())
        
        ent = entropia(header)
        if ent > 7.5:
            return 'DRM', f'Possível criptografia (entropia {ent:.2f})'
        
        return 'FORMATO_ERRADO', f'Formato não reconhecido'
        
    except Exception as e:
        return 'ERRO', str(e)

def diagnosticar(pasta):
    """Diagnostica toda a pasta"""
    print(f"🔍 Diagnosticando: {pasta}")
    print("=" * 60)
    
    formatos = ('.mp3', '.wav', '.ogg', '.m4a', '.flac')
    arquivos = []
    
    for raiz, _, nomes in os.walk(pasta):
        for nome in nomes:
            if nome.lower().endswith(formatos):
                arquivos.append(os.path.join(raiz, nome))
    
    total = len(arquivos)
    print(f"Total de arquivos: {total}")
    print("Analisando...\n")
    
    resultados = {
        'OK': [],
        'DRM': [],
        'CORROMPIDO': [],
        'VAZIO': [],
        'FORMATO_ERRADO': [],
        'ERRO': []
    }
    
    for i, caminho in enumerate(arquivos):
        if i % 500 == 0 and i > 0:
            print(f"  Progresso: {i}/{total}...")
        
        status, motivo = verificar_arquivo(caminho)
        resultados[status].append({
            'caminho': caminho,
            'motivo': motivo,
            'tamanho': os.path.getsize(caminho)
        })
    
    # Resumo
    print("\n" + "=" * 60)
    print("📊 RESULTADO")
    print("=" * 60)
    
    for status in ['OK', 'DRM', 'CORROMPIDO', 'VAZIO', 'FORMATO_ERRADO', 'ERRO']:
        qtd = len(resultados[status])
        pct = (qtd / total * 100) if total > 0 else 0
        emoji = {
            'OK': '✅',
            'DRM': '🔒',
            'CORROMPIDO': '💥',
            'VAZIO': '📭',
            'FORMATO_ERRADO': '❓',
            'ERRO': '⚠️ '
        }.get(status, '  ')
        print(f"{emoji} {status:15s}: {qtd:6d} ({pct:5.1f}%)")
    
    # Gera relatório
    relatorio = "relatorio_biblioteca.txt"
    with open(relatorio, 'w', encoding='utf-8') as f:
        f.write("# Relatório de Diagnóstico da Biblioteca\n")
        f.write(f"# Pasta: {pasta}\n")
        f.write(f"# Total: {total} arquivos\n")
        f.write(f"# Data: {__import__('time').strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 70 + "\n\n")
        
        # Resumo
        f.write("RESUMO:\n")
        for status in ['OK', 'DRM', 'CORROMPIDO', 'VAZIO', 'FORMATO_ERRADO', 'ERRO']:
            qtd = len(resultados[status])
            f.write(f"  {status}: {qtd}\n")
        f.write("\n" + "=" * 70 + "\n\n")
        
        # Lista de problemas
        for status in ['DRM', 'CORROMPIDO', 'VAZIO', 'FORMATO_ERRADO', 'ERRO']:
            arquivos_prob = resultados[status]
            if not arquivos_prob:
                continue
            
            f.write(f"\n{'='*70}\n")
            f.write(f"PROBLEMA: {status} ({len(arquivos_prob)} arquivos)\n")
            f.write(f"{'='*70}\n\n")
            
            for item in arquivos_prob:
                f.write(f"📁 {os.path.basename(item['caminho'])}\n")
                f.write(f"   {item['caminho']}\n")
                f.write(f"   Motivo: {item['motivo']}\n")
                f.write(f"   Tamanho: {item['tamanho']:,} bytes\n\n")
    
    print(f"\n📄 Relatório salvo: {relatorio}")
    print(f"   Local: {os.path.abspath(relatorio)}")
    
    # Estatísticas extras
    if resultados['DRM']:
        espaco_perdido = sum(item['tamanho'] for item in resultados['DRM'])
        espaco_mb = espaco_perdido / (1024 * 1024)
        print(f"\n💾 Espaço em disco ocupado por DRM: {espaco_mb:.1f} MB")
    
    # Pergunta se quer mover os ruins
    ruins = resultados['DRM'] + resultados['CORROMPIDO'] + resultados['VAZIO'] + resultados['FORMATO_ERRADO']
    if ruins:
        print(f"\n⚠️  {len(ruins)} arquivos com problema encontrados.")
        print(f"   Sugestão: mover todos para uma pasta separada")
        
        resp = input("\nMover arquivos com problema para '_arquivos_com_erro'? (s/n): ").lower()
        if resp == 's':
            pasta_destino = os.path.join(pasta, '_arquivos_com_erro')
            os.makedirs(pasta_destino, exist_ok=True)
            
            movidos = 0
            for item in ruins:
                try:
                    nome = os.path.basename(item['caminho'])
                    destino = os.path.join(pasta_destino, nome)
                    # Evita sobrescrever
                    contador = 1
                    base, ext = os.path.splitext(destino)
                    while os.path.exists(destino):
                        destino = f"{base}_{contador}{ext}"
                        contador += 1
                    
                    os.rename(item['caminho'], destino)
                    movidos += 1
                except Exception as e:
                    print(f"Erro ao mover {item['caminho']}: {e}")
            
            print(f"✅ {movidos} arquivos movidos para:")
            print(f"   {pasta_destino}")
    
    return resultados

if __name__ == "__main__":
    if len(sys.argv) > 1:
        pasta = sys.argv[1]
    else:
        pasta = input("Caminho da pasta de músicas: ").strip().strip('"')
    
    if not os.path.exists(pasta):
        print(f"❌ Pasta não existe: {pasta}")
        sys.exit(1)
    
    diagnosticar(pasta)