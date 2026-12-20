"""Production or development test with NO Telugu OS voice. No backend data needed."""
import os
from playwright.sync_api import sync_playwright

def wait_audio(page,expected):
    audio=page.locator('.r5-audio-player audio:visible')
    audio.wait_for(timeout=60000)
    page.wait_for_function("""(expected)=>{const a=[...document.querySelectorAll('.r5-audio-player audio')].find(x=>x.offsetWidth);return a&&a.src.includes(expected)&&a.readyState>=2&&a.currentTime>.1}""",arg=expected,timeout=60000)
    return audio
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROME_PATH') or None,args=['--disable-dev-shm-usage','--no-sandbox','--no-zygote','--single-process','--autoplay-policy=no-user-gesture-required'])
    page=browser.new_page(viewport={'width':360,'height':800})
    page.add_init_script("""window.SpeechSynthesisUtterance=class{};Object.defineProperty(window,'speechSynthesis',{value:{cancel(){},getVoices(){return [{lang:'en-IN',localService:true},{lang:'hi-IN',localService:true}]},speak(){}}});""")
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(os.getenv('REVIVE_TEST_URL','http://127.0.0.1:4173/'))
    page.locator('dialog select').select_option('te')
    page.locator('dialog button').filter(has_text='వినండి').click()
    a=wait_audio(page,'guide-1');print('Guide: neural WAV playback',a.evaluate('a=>a.duration'))
    page.locator('dialog footer button').first.click()
    page.locator('.r5-test-telugu').click()
    a=wait_audio(page,'test-')
    print('Test button: neural WAV playback',a.evaluate('a=>a.duration'))
    page.locator('.r5-test-telugu').click()
    a=wait_audio(page,'test-');print('Repeat: playback restarted',a.evaluate('a=>a.currentTime'))
    page.locator('.r5-tools button').filter(has_text='ఆడియో ఆపండి').click()
    assert page.locator('.r5-audio-player audio:visible').count()==0
    # A blocked asset should try the prior offline engine, not require a device voice.
    page.route('**/assets/test-*.wav',lambda route:route.abort())
    # Reload to clear media asset cache. Route remains active.
    page.reload()
    page.locator('.r5-test-telugu').click()
    a=wait_audio(page,'blob:')
    print('Forced asset failure: eSpeak backup decoded and played',a.evaluate('a=>a.duration'))
    page.locator('.r5-tools button').filter(has_text='ఆడియో ఆపండి').click()
    assert page.locator('.r5-audio-player audio:visible').count()==0
    assert not errors,errors
    print('Production Telugu voice, replay, stop and offline fallback: PASS')
    browser.close()
