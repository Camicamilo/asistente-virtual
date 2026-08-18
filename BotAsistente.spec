# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['bot_asistente.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('icon.ico', '.'),  # Incluye el ícono
        ('bot.py', '.')     # Incluye el módulo bot
    ],
    hiddenimports=[
        'pyttsx3.drivers',
        'pyttsx3.drivers.sapi5',
        'speech_recognition',
        'pycaw.pycaw',
        'pythoncom',
        'huggingface_hub.inference._client',
        'pygame._sdl2'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='AsistenteVirtual',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # True para depuración
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='icon.ico',  # Especifica el ícono
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='AsistenteVirtual',
)