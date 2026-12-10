#!/usr/bin/env python3
"""Read retained XA sectors; output metadata only, never audio/video content."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import struct
from analyze_disc import FormatError, SYNC, write_json, write_csv

def inspect_stream(path):
    groups = defaultdict(Counter)
    frames = set(); video_sizes = Counter(); sector_count=0; form2=0
    sha = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(2352), b''):
            sha.update(b)
            if len(b)!=2352 or b[:12]!=SYNC or b[15]!=2 or b[16:20]!=b[20:24]:
                raise FormatError(f'Invalid retained XA sector in {path.name} at {sector_count}')
            sector_count+=1
            file_id, channel, submode, coding=b[16:20]
            form2+=bool(submode & 0x20)
            g=groups[(file_id,channel,coding)]
            g['sectors']+=1
            g['audio_sectors']+=bool(submode & 4)
            g['video_sectors']+=bool(submode & 2)
            g['data_sectors']+=bool(submode & 8)
            # STR video chunk header, not a decoded/verified MDEC frame.
            if len(b)>=56 and b[24:28]==b'\x60\x01\x01\x80':
                chunk,total,frame,size,w,h=struct.unpack_from('<HHIIHH',b,28)
                if total and chunk<total and 0<w<=1024 and 0<h<=512:
                    frames.add(frame); video_sizes[(w,h)]+=1
    channels=[]
    for (file_id,channel,coding), counts in sorted(groups.items()):
        stereo_bits=coding & 3; rate_bits=(coding>>2)&3; bit_bits=(coding>>4)&3
        valid=stereo_bits in (0,1) and rate_bits in (0,1) and bit_bits in (0,1) and not coding&0x80
        rate=(37800,18900)[rate_bits] if rate_bits<2 else None
        bits=(4,8)[bit_bits] if bit_bits<2 else None
        chans=(1,2)[stereo_bits] if stereo_bits<2 else None
        # Encoded sample capacity, not actual decoded duration (ADPCM not decoded).
        capacity=(4032 if bits==4 else 2016)//chans if valid else None
        channels.append({'file_id':file_id,'channel':channel,'coding_hex':f'{coding:02x}',**counts,'coding_valid':valid,'sample_rate_hz':rate if counts['audio_sectors'] else None,'bits_per_sample':bits if counts['audio_sectors'] else None,'channels':chans if counts['audio_sectors'] else None,'audio_sampleframe_capacity':counts['audio_sectors']*capacity if valid and counts['audio_sectors'] else None,'duration_seconds':None,'duration_status':'unbekannt'})
    return {'raw_sector_count':sector_count,'raw_bytes':sector_count*2352,'form2_sector_count':form2,'raw_sha256':sha.hexdigest(),'channels':channels,'str_frame_number_candidates':len(frames),'str_dimensions_candidates':[{'width':k[0],'height':k[1],'sectors':v} for k,v in sorted(video_sizes.items())], 'status':'gemessen','decoded_audio_duration_seconds':None}

def analyze(source,out):
    source=Path(source); out=Path(out); out.mkdir(parents=True,exist_ok=True)
    rows=[]; channels=[]
    for path in sorted(source.rglob('*.sectors2352')):
        row={'path':path.relative_to(source).as_posix().removesuffix('.sectors2352'),**inspect_stream(path)}
        channels.extend({'path':row['path'],**c} for c in row['channels'])
        rows.append(row)
    write_json(out/'streams.json',rows)
    write_csv(out/'streams.csv',rows,['path','raw_sector_count','raw_bytes','form2_sector_count','raw_sha256','str_frame_number_candidates','status','decoded_audio_duration_seconds'])
    write_csv(out/'channels.csv',channels,['path','file_id','channel','coding_hex','sectors','audio_sectors','video_sectors','data_sectors','coding_valid','sample_rate_hz','bits_per_sample','channels','audio_sampleframe_capacity','duration_seconds','duration_status'])
    write_json(out/'summary.json',{'files':len(rows),'raw_sectors':sum(r['raw_sector_count'] for r in rows),'form2_sectors':sum(r['form2_sector_count'] for r in rows),'limitations':['XA coding interpreted from subheaders, ADPCM not decoded.', 'STR chunk headers are candidates; frames not reassembled/MDEC decoded.', 'Frame counts are unique header IDs within each file; no gameplay visibility claim.', 'No exact duration inferred from disc extent or interleaved sector count.']})
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('source',type=Path); p.add_argument('--out',type=Path,default=Path('reports/streams')); a=p.parse_args()
    try: rows=analyze(a.source,a.out)
    except (FormatError,OSError) as e: p.exit(2,f'Stream analysis failed: {e}\n')
    print(f'{len(rows)} XA/STR extents inventoried')
if __name__=='__main__': main()
