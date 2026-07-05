"""Entry point for running from source and for PyInstaller.

Running this file by absolute path (e.g. from the login autostart entry) puts its
own directory on sys.path[0], so `import screenshot_tool` works regardless of the
current working directory.
"""

from screenshot_tool.main import main

if __name__ == "__main__":
    main()
