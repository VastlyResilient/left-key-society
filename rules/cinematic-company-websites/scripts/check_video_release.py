"""Fail closed on incomplete/failed video review. Does not generate, spend or publish."""
import argparse, hashlib, json
from pathlib import Path
CHECKS=('story','causality','contact','anatomy','identity','geometry','lighting','artifacts','ending','desktop_crop','mobile_crop')
def validate(review):
    errors=[]
    if review.get('status')!='accepted':errors.append('Review is not accepted')
    clip=Path(review.get('clip',''))
    if not clip.is_file():errors.append('Clip missing')
    elif hashlib.sha256(clip.read_bytes()).hexdigest()!=review.get('sha256'):errors.append('Clip differs from reviewed hash')
    for name in CHECKS:
        item=review.get('checks',{}).get(name,{})
        if item.get('result')!='pass' or not item.get('finding','').strip():errors.append('Missing/failed check: '+name)
    if not review.get('events'):errors.append('No critical-event inspection record')
    for item in review.get('events',[]):
        if not isinstance(item.get('time_seconds'),(int,float)) or not item.get('finding'):errors.append('Incomplete event record')
    evidence=review.get('evidence',[])
    if not evidence or any(not Path(p).is_file() for p in evidence):errors.append('Inspection evidence missing')
    return errors
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('review');args=parser.parse_args()
    errors=validate(json.loads(Path(args.review).read_text()))
    print('\n'.join(errors) if errors else 'Review record complete; clip matches reviewed hash. This is a record check, not a physics detector.')
    raise SystemExit(bool(errors))
