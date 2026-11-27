"""make.fun entry: draws 'The World in One Page' for 26 November 2026.

Writes entry.png into $MAKEFUN_OUTPUT_DIR (default /output), rendered from
src/news.json with standard-library Python only. Should drawing ever fail,
the pre-rendered entry.png shipped beside this file is copied instead, so
every run still leaves the same valid image.
"""
import os
import shutil
import sys

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'src'))


def main():
    out_dir = os.environ.get('MAKEFUN_OUTPUT_DIR', '/output')
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, 'entry.png')
    try:
        import build_image
        info = build_image.render(target)
        print('wrote %s (%d bytes, %d stories, overflow=%s)'
              % (target, info['bytes'], info['stories'], info['overflow']))
    except Exception as exc:  # keep the entry valid even if drawing breaks
        shutil.copyfile(os.path.join(ROOT, 'entry.png'), target)
        print('render failed (%r); copied the bundled entry.png' % (exc,))


if __name__ == '__main__':
    main()
