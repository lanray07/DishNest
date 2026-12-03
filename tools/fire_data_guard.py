"""Reject failed remote reads before comparing ordinary-app data snapshots."""
def persistent_paths(root, listing, package='com.dishnest.app'):
    if root.strip() not in ('/data/data/' + package, '/data/user/0/' + package):
        raise ValueError('Ordinary owner storage is unreadable; preservation cannot be verified')
    lines = listing.splitlines()
    if any(line and not line.startswith('./') for line in lines):
        raise ValueError('Unexpected ordinary storage listing; preservation cannot be verified')
    paths = [line for line in lines if line.startswith(('./databases/', './shared_prefs/', './files/', './no_backup/'))]
    if not paths:
        raise ValueError('No persistent ordinary data found; do not claim an unchanged recovery snapshot')
    return paths
