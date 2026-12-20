"""Run a REAL 100-image photo evaluation (requires users' labelled images and Gemini API).
CSV columns: file,label_category,label_condition,image_mode
Example: photos/chair01.jpg,Furniture,good,single
Usage: python -m backend.scripts.evaluate_images evidence/100_images.csv
"""
import csv,sys,time,mimetypes,json
from pathlib import Path
from backend.services.vision import identify_item

def evaluate(csv_file):
    path=Path(csv_file).resolve()
    rows=list(csv.DictReader(path.open(encoding='utf-8-sig',newline='')))
    if len(rows)<100:raise SystemExit(f'Need >=100 labelled images; found {len(rows)}. Do not claim 80% accuracy before evaluation.')
    results=[]
    for index,row in enumerate(rows,1):
        photo=(path.parent/row['file']).resolve()
        if not photo.is_file():raise FileNotFoundError(photo)
        mime=mimetypes.guess_type(str(photo))[0] or 'image/jpeg'
        start=time.perf_counter()
        try:
            r=identify_item(photo.read_bytes(),mime,row.get('label_category','Other'),row.get('image_mode','single'))
            found=r['objects'][0] if r['objects'] else {}
            category=found.get('category','');condition=found.get('condition','')
            err=''
        except Exception as exc:
            category='';condition='';err=str(exc)
        duration=round(time.perf_counter()-start,3)
        results.append({'file':row['file'],'label_category':row['label_category'],'predicted_category':category,
                        'category_correct':category.lower()==row['label_category'].lower(),
                        'label_condition':row.get('label_condition',''), 'predicted_condition':condition,
                        'condition_correct':condition.lower()==row.get('label_condition','').lower() if row.get('label_condition') else '',
                        'latency_s':duration,'error':err})
        print(f'{index}/{len(rows)} {row["file"]} category: {category} latency: {duration}s')
    out=path.parent/'evaluation_results.csv'
    with out.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(results[0]));w.writeheader();w.writerows(results)
    accuracy=sum(r['category_correct'] for r in results)/len(results)*100
    condition_rows=[r for r in results if r['label_condition']]
    condition_accuracy=sum(r['condition_correct'] for r in condition_rows)/len(condition_rows)*100 if condition_rows else None
    print(json.dumps({'images':len(results),'category_accuracy_pct':round(accuracy,2),'condition_accuracy_pct':round(condition_accuracy,2) if condition_accuracy is not None else None,
                      'identification_under_3s':sum(r['latency_s']<3 and not r['error'] for r in results),'total':len(results),
                      'results_csv':str(out)},indent=2))
if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: python -m backend.scripts.evaluate_images evidence/100_images.csv')
    evaluate(sys.argv[1])
