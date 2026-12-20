from playwright.sync_api import sync_playwright
from pathlib import Path
import json, time, sys, os
origin=os.environ.get('REVIVE_TEST_URL','http://127.0.0.1:5173')
axe_path=os.environ.get('AXE_JS','frontend/node_modules/axe-core/axe.min.js')
output=Path(os.environ.get('R5_SCAN_OUTPUT','evidence/r5/scan_results.json'))
output.parent.mkdir(parents=True,exist_ok=True)
results=[]
def scan(page,label):
 page.wait_for_timeout(160)
 dims=page.evaluate("({width:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,body:document.body.scrollWidth})")
 page.add_script_tag(path=axe_path)
 r=page.evaluate("""async()=>await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})""")
 errors=[{'id':i['id'],'impact':i['impact'],'nodes':[{'target':n['target'],'summary':n.get('failureSummary','')} for n in i['nodes']]} for i in r['violations']]
 result={'screen':label,'dimensions':dims,'violations':errors}
 results.append(result);print(label,dims,[(i['id'],i['impact'],len(i['nodes'])) for i in errors],flush=True)
 output.write_text(json.dumps(results,ensure_ascii=False,indent=2))
def telugu_audio(page,label,expected_key=None):
 audio=page.locator('.r5-audio-player audio:visible')
 audio.wait_for(timeout=60000)
 page.wait_for_function("""()=>{const a=document.querySelector('.r5-audio-player audio');return a&&a.readyState>=2&&a.duration>0}""",timeout=60000)
 info=audio.evaluate("""async a=>{const b=new Uint8Array(await (await fetch(a.src)).arrayBuffer());return {duration:a.duration,bytes:b.length,header:String.fromCharCode(...b.slice(0,4)),format:String.fromCharCode(...b.slice(8,12)),nonzero:b.slice(44).some(x=>x!==0)}}""")
 if expected_key:
  assert expected_key in audio.get_attribute('src'),audio.get_attribute('src')
 assert info['header']=='RIFF' and info['format']=='WAVE' and info['bytes']>44 and info['nonzero'],info
 page.wait_for_function("""()=>{const a=document.querySelector('.r5-audio-player audio');return a&&a.currentTime>0.1}""",timeout=15000)
 assert not page.evaluate("window.__spoken.some(x=>x.lang==='te-IN')")
 print(label,'Indian Telugu neural WAV decoded and playing:',info,flush=True)
def goto(page,path):
 page.goto(origin+path,wait_until='networkidle')
 page.wait_for_timeout(300)
def lang(page,value):
 page.locator('.r5-tools select').select_option(value)
 page.wait_for_timeout(180)
 assert page.locator('html').get_attribute('lang')==value
def navigate(page,target):
 page.locator('.sidebar-toggle').click()
 page.locator('.sidebar-link').filter(has_text=target).click()
 page.wait_for_timeout(350)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get('CHROME_PATH') or None,args=['--disable-dev-shm-usage','--no-sandbox','--no-zygote','--single-process','--disable-gpu','--autoplay-policy=no-user-gesture-required'])
 page=b.new_page(viewport={'width':360,'height':800},device_scale_factor=1,locale='en-IN')
 errs=[];page.on('pageerror',lambda e:errs.append(str(e)))
 # Simulate a device with English/Hindi voices but NO Telugu voice. Bundled Indian Telugu neural voice WAV playback is real.
 page.add_init_script("""window.__spoken=[];window.SpeechSynthesisUtterance=class {constructor(text){this.text=text}};Object.defineProperty(window,'speechSynthesis',{value:{cancel(){},getVoices(){return ['en-IN','hi-IN'].map(lang=>({lang,name:lang}))},speak(x){window.__spoken.push({text:x.text,lang:x.lang})}}});""")
 goto(page,'/');assert page.locator('dialog').is_visible(),page.locator('body').inner_text()[:400]
 scan(page,'onboarding-en')
 page.locator('dialog select').select_option('te')
 assert page.locator('html').get_attribute('lang')=='te'
 for _ in range(4):page.locator('dialog footer .r5-primary').click()
 assert page.locator('dialog progress').get_attribute('value')=='5'
 page.locator('dialog footer .r5-primary').click()
 assert not page.locator('dialog').is_visible()
 page.locator('.r5-test-telugu').click()
 telugu_audio(page,'test-button-te','test.wav')
 scan(page,'home-te')
 page.locator('.r5-tools button').filter(has_text='ఆడియో ఆపండి').click()
 assert page.locator('.r5-audio-player audio:visible').count()==0

 goto(page,'/login');scan(page,'login-te')
 goto(page,'/register');scan(page,'register-te')
 goto(page,'/login')
 page.locator('#email').fill('user@example.com');page.locator('#password').fill('DemoPass123!');page.locator('.login-submit').click()
 page.wait_for_url('**/dashboard',timeout=10000);page.wait_for_timeout(500);assert page.evaluate("JSON.parse(localStorage.getItem('revive-session')).user.role")=='user'
 scan(page,'dashboard-te')
 page.locator('.welcome-button').first.click()
 page.wait_for_timeout(350);scan(page,'smart-before-te')
 # use original value codes, visible text translated
 page.locator('.phase-grid select').first.select_option('Plastic')
 page.locator('.phase-grid input').first.fill('Bottle')
 # choose condition and REUSE optional action by canonical values
 page.locator('select').filter(has=page.locator('option[value="good"]')).select_option('good')
 page.locator('select').filter(has=page.locator('option[value="REUSE"]')).select_option('REUSE')
 page.locator('.phase-panel button.phase-button').nth(1).click()
 page.locator('.phase-highlight').wait_for(timeout=10000)
 assert 'మళ్లీ వాడుకోవడం' in page.locator('.phase-highlight').inner_text()
 telugu_audio(page,'recommendation-te','reuse.wav')
 scan(page,'recommendation-te')

 lang(page,'hi')
 assert 'पुनः उपयोग' in page.locator('.phase-highlight').inner_text()
 page.locator('.r5-listen').last.click()
 assert page.evaluate("window.__spoken.some(x=>x.lang==='hi-IN'&&/[\u0900-\u097f]/.test(x.text))")
 scan(page,'recommendation-hi')
 # Switch to English without losing current recommendation.
 lang(page,'en');assert 'reuse' in page.locator('.phase-highlight').inner_text().lower()
 page.locator('.r5-listen').last.click()
 assert page.evaluate("window.__spoken.some(x=>x.lang==='en-IN')")
 page.locator('button').filter(has_text='Save reused item to my account').click()
 page.wait_for_timeout(450)
 navigate(page,'My Impact');scan(page,'impact-en')
 if page.locator('.r3-record').count():
  page.locator('.r3-record input[type=number]').first.fill('1');page.locator('.r3-record input[type=checkbox]').first.check();page.locator('.r3-record button').first.click();page.wait_for_timeout(400)
  assert '30' in page.locator('.r3-stats').inner_text()
 lang(page,'hi');scan(page,'impact-hi')
 page.locator('.r5-tools button').last.click();assert page.locator('dialog').is_visible();scan(page,'onboarding-replay-hi')
 page.locator('dialog header button').click();lang(page,'en')
 navigate(page,'Leaderboard');scan(page,'leaderboard-en')
 navigate(page,'Monthly Reports');scan(page,'reports-en')
 navigate(page,'Browse Items');scan(page,'marketplace-en')
 navigate(page,'My Pickups');scan(page,'pickups-en')
 navigate(page,'My Profile');scan(page,'profile-en')
 # New donation flow and resale form in Hindi, real local decision API.
 lang(page,'hi');navigate(page,'स्मार्ट रिवाइव')
 page.locator('.phase-grid select').first.select_option('Plastic')
 page.locator('.phase-grid input').first.fill('प्लास्टिक डिब्बा')
 page.locator('select').filter(has=page.locator('option[value="good"]')).select_option('good')
 page.locator('select').filter(has=page.locator('option[value="DONATE"]')).select_option('DONATE')
 page.locator('.phase-panel button.phase-button').nth(1).click()
 page.locator('.phase-highlight').wait_for(timeout=10000)
 scan(page,'donation-hi')
 page.locator('.phase-info input').last.fill('Kakinada')
 page.locator('.phase-info .phase-secondary').last.click()
 page.locator('.phase-info .phase-status.success').wait_for(timeout=10000)
 scan(page,'pickup-request-hi')
 page.locator('.phase-action').filter(has_text='पुनर्बिक्री').click()
 scan(page,'resale-hi')
 # Log in as organization using the same real API; do not use real external partners.
 lang(page,'en');page.locator('.sidebar-toggle').click();page.locator('button.sidebar-logout').click();page.wait_for_url('**/login')
 page.locator('#email').fill('partner@example.com');page.locator('#password').fill('DemoPass123!');page.locator('.login-submit').click()
 page.wait_for_url('**/dashboard');page.wait_for_timeout(400)
 lang(page,'te');navigate(page,'సంస్థ ఇన్‌బాక్స్');scan(page,'organization-te')

 print('page errors',errs,flush=True);assert not errs,errs
 assert all(r['dimensions']['scroll']<=360 and r['dimensions']['body']<=360 and not r['violations'] for r in results), 'Accessibility or overflow regression; see scan JSON.'
 print('R5 main workflow, 3 languages, bundled Indian Telugu neural WAV playback plus English/Hindi voice API mock, 5 step onboarding and replay: PASS',flush=True)
 b.close()
