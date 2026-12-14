import threading

from pynput.keyboard import GlobalHotKeys

def get_wakeup_keypress_event():
    return threading.Event()

def get_text_mode_keypress_event():
    return threading.Event()

def on_press(event):
    if event.is_set():
        event.clear()
    else:
        event.set()

def load_keypress(wakeup, text_mode):
    hotkey = GlobalHotKeys({
        #wake change
        "<ctrl>+<alt>+y":lambda:on_press(wakeup),
        "<ctrl>+<alt>+q":lambda:on_press(text_mode),
    })
    hotkey.start()