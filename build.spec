# PyInstaller spec: pyinstaller build.spec
# Produces dist/HsBattleSkipper.exe with an embedded UAC-elevation manifest.

a = Analysis(
    ['python assets/main.py'],
    pathex=['python assets'],
    binaries=[],
    datas=[],
    hiddenimports=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='HsBattleSkipper',
    debug=False,
    strip=False,
    upx=False,
    console=False,
    uac_admin=True,
    icon='hsd.ico',
)
