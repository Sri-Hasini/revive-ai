"""Explainable decision assistance, with conservative safety gates and optional seller preference."""
from __future__ import annotations
from urllib.parse import quote

CATEGORIES=['Electronics','Furniture','Clothing','Books','Plastic','Glass','Metal','Paper','Home Essentials','Other']
ACTIONS=['REUSE','REPAIR','DONATE','RECYCLE','RESALE']
# Mandatory questions intentionally kept minimal for Plastic, Glass, Paper and Metal.
QUESTIONS={
 'Electronics': [
  {'key':'working','label':'Does the electronic item switch on and work safely?','type':'select','options':['yes','no','unknown'],'required':True},
  {'key':'fault','label':'What is its main fault or issue?','type':'select','options':['none','battery','screen','power','other','unknown'],'required':True}],
 'Furniture':[
  {'key':'stable','label':'Is the furniture structurally stable?','type':'select','options':['yes','no','unknown'],'required':True},
  {'key':'damage','label':'What condition issue does it have?','type':'select','options':['none','scratches','loose joints','broken part','other'],'required':True}],
 'Clothing':[
  {'key':'wearable','label':'Is the clothing clean and wearable?','type':'select','options':['yes','no','unknown'],'required':True}],
 'Books':[
  {'key':'readable','label':'Are the pages readable and mostly complete?','type':'select','options':['yes','no','unknown'],'required':True}],
 'Home Essentials':[
  {'key':'safe','label':'Is the item safe and functional to use?','type':'select','options':['yes','no','unknown'],'required':True}],
 'Plastic':[], 'Glass':[], 'Metal':[], 'Paper':[], 'Other':[],
}
REPAIR_HELP={
 'Electronics':('iFixit - electronics repair guides','https://www.ifixit.com/'),
 'Furniture':('Repair guidance search','https://www.youtube.com/results?search_query=furniture+repair+guide'),
 'Clothing':('Clothing mending guides','https://www.youtube.com/results?search_query=clothing+mending+tutorial'),
 'Books':('Bookbinding and repair guides','https://www.youtube.com/results?search_query=book+repair+guide'),
 'Home Essentials':('Household item repair guides','https://www.youtube.com/results?search_query=household+item+repair+tutorial'),
}
RESALE_FIELDS={
 'Electronics':['brand','model','age_years','storage_or_capacity','battery_health','accessories'],
 'Furniture':['material','dimensions','age_years','damage_details'],
 'Clothing':['brand','size','fabric','wear_details'],
 'Books':['title','author','edition','language'],
 'Plastic':['material_type','dimensions'],
 'Glass':['type','dimensions'],
 'Metal':['metal_type','weight_kg'],
 'Paper':['type','quantity'],
 'Home Essentials':['brand','material','dimensions','age_years'],
 'Other':['brand','size','details'],
}

def evaluate(name,category,condition='unknown',answers=None,desired_action=None,notes=''):
    category=category if category in CATEGORIES else 'Other'
    condition=(condition or 'unknown').lower()
    if condition not in ('excellent','good','fair','poor','unknown'): condition='unknown'
    answers=answers or {}
    preferred=(desired_action or '').upper()
    if preferred not in ACTIONS: preferred=''
    explicit_preference=bool(preferred)
    inferred_from_notes=''
    if not preferred and notes:
        low=notes.lower()
        intent_rules=[('RESALE',('sell','resale','earn money','financial return','price','buyer','అమ్మ','విక్రయ','बेच','बिक्री')),
                      ('REPAIR',('repair','fix','mend','broken','మరమ్మతు','मरम्मत')),
                      ('DONATE',('donate','give away','charity','ngo','దానం','दान')),
                      ('REUSE',('reuse','repurpose','upcycle','reuse idea','planter','పునర్వినియోగ','पुनः उपयोग','दोबारा उपयोग')),
                      ('RECYCLE',('recycle','scrap','dispose','రీసైకిల్','రీసైక్లింగ్','पुनर्चक्रण'))]
        for label,keywords in intent_rules:
            if any(k in low for k in keywords):
                preferred=label;inferred_from_notes=label;break
    good=condition in ('excellent','good')
    unsafe=False; broken=False
    if category=='Electronics':
        unsafe=answers.get('working')=='unknown' and condition=='poor'
        broken=answers.get('working')=='no' or answers.get('fault') not in (None,'none','unknown')
    elif category=='Furniture':
        broken=answers.get('stable')=='no' or answers.get('damage') in ('loose joints','broken part')
    elif category=='Clothing':
        broken=answers.get('wearable')=='no'
    elif category=='Books':
        broken=answers.get('readable')=='no'
    elif category=='Home Essentials':
        broken=answers.get('safe')=='no'
        unsafe=answers.get('safe')=='unknown' and condition=='poor'

    if category=='Glass' and condition=='poor': unsafe=True
    if category=='Electronics' and broken and answers.get('fault')=='battery': unsafe=True
    eligible_resale=good and not broken and not unsafe and category not in ('Paper',)
    eligible_donate=(good or condition=='fair') and not broken and not unsafe
    eligible_repair=broken and category in REPAIR_HELP and not unsafe
    eligible_reuse=not unsafe and (good or condition=='fair')

    if unsafe:
        action='RECYCLE'
        reason='Potentially unsafe or damaged material needs suitable specialist collection; avoid normal reuse or resale.'
    elif eligible_repair:
        action='REPAIR'
        reason=f'The {name} has a reported fault and may have repair value before disposal.'
    elif eligible_donate:
        action='DONATE'
        reason=f'The {name} appears usable and could benefit another person or organization.'
    elif eligible_reuse:
        action='REUSE'
        reason=f'The {name} may be repurposed or used again to avoid unnecessary waste.'
    else:
        action='RECYCLE'
        reason=f'The {name} may not be suitable for direct reuse; seek a suitable material recycler.'
    eligibility={'REUSE':eligible_reuse,'REPAIR':eligible_repair,'DONATE':eligible_donate,'RECYCLE':True,'RESALE':eligible_resale}
    if preferred and eligibility.get(preferred):
        action=preferred
        reason=f'You preferred {preferred.lower()}. Based on the item condition and answers, this appears suitable. '+reason
    elif preferred and not eligibility.get(preferred):
        reason=f'Your preferred {preferred.lower()} option is not recommended for this condition. '+reason
    if inferred_from_notes:
        reason += f' Your optional note suggests {inferred_from_notes.lower()}; this was checked against suitability rules.'
    elif notes and not explicit_preference:
        reason += ' We considered your additional idea; assess its safety and practicality before proceeding.'
    repair=REPAIR_HELP.get(category,('General repair tutorials',f'https://www.youtube.com/results?search_query={quote(category)}+repair+DIY'))
    return {
      'recommended_action':action,'reason':reason,
      'alternatives':[a for a in ACTIONS if a!=action and eligibility[a]],
      'eligibility':eligibility,
      'repair_guides':[{'title':repair[0],'url':repair[1]}] if eligible_repair or action=='REPAIR' else [],
      'reuse_ideas':[
        f'Clean and safely repurpose the {name} for a different household use.',
        'Share with another household member if it is still safe and functional.'
      ] if eligible_reuse else [],
      'resale_suitable':eligible_resale,
      'resale_fields':RESALE_FIELDS[category],
      'preferred_action_applied':bool(preferred and action==preferred),
      'inferred_preference_from_note':inferred_from_notes or None,
      'method':'transparent decision rules using user answers and visual condition estimate',
      'note':'AI photo interpretation cannot confirm hidden damage or electrical safety.'
    }
