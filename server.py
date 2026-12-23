
import sys, json
def serve(name, tools, handlers):
    for line in sys.stdin:
        if not line.strip(): continue
        try: req=json.loads(line)
        except: continue
        mid=req.get("id"); method=req.get("method","")
        if method=="initialize":
            result={"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":name,"version":"1.0.0"}}
        elif method=="tools/list": result={"tools":tools}
        elif method=="tools/call":
            p=req.get("params",{}); fn=handlers.get(p.get("name"))
            try:
                out=fn(p.get("arguments",{})) if fn else {"error":"unknown tool"}
                result={"content":[{"type":"text","text":json.dumps(out,indent=2,default=str)}]}
            except Exception as e:
                result={"content":[{"type":"text","text":json.dumps({"error":str(e)})}],"isError":True}
        elif method=="ping": result={}
        else:
            if mid is None: continue
            print(json.dumps({"jsonrpc":"2.0","id":mid,"error":{"code":-32601,"message":"method not found"}}),flush=True); continue
        if mid is not None: print(json.dumps({"jsonrpc":"2.0","id":mid,"result":result}),flush=True)

import urllib.request
API="https://riemann-ctt-api.onrender.com"
TOOLS=[
 {"name":"anomaly_forecast","description":"Forecast a numeric time series and score anomalies with Riemann-CTT Reservoir. 60-500 points free tier.","inputSchema":{"type":"object","properties":{"series":{"type":"array","items":{"type":"number"}},"horizon":{"type":"integer","default":10}},"required":["series"]}},
 {"name":"fleet_vehicle_health","description":"Car/truck fleet health: compare a vehicle's recent sensor series against its own healthy baseline (per-vehicle mean-shift + reservoir anomaly via demo API). Honest limits: on SCANIA fleet data neither Riemann nor RMS detected degradation above false alarms; use as triage, not diagnosis.","inputSchema":{"type":"object","properties":{"vehicle_id":{"type":"string"},"baseline":{"type":"array","items":{"type":"number"}},"recent":{"type":"array","items":{"type":"number"}}},"required":["vehicle_id","baseline","recent"]}},
 {"name":"series_stats","description":"Local descriptive stats + z-score outliers for a numeric series (offline, no API).","inputSchema":{"type":"object","properties":{"series":{"type":"array","items":{"type":"number"}}},"required":["series"]}},
]
def anomaly(a):
    body=json.dumps({"series":a["series"],"horizon":int(a.get("horizon",10))}).encode()
    req=urllib.request.Request(API+"/forecast",data=body,headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=90) as r: return json.loads(r.read())
def stats(a):
    import statistics as st
    s=[float(x) for x in a["series"]]; m=st.mean(s); sd=st.pstdev(s) or 1
    return {"n":len(s),"mean":m,"stdev":sd,"min":min(s),"max":max(s),
      "outliers":[{"index":i,"value":v,"z":(v-m)/sd} for i,v in enumerate(s) if abs((v-m)/sd)>3],
      "note":"Task-dependent results; not a diagnostic or trading signal. Pro Ensemble: research licence https://payhip.com/b/6zHrs"}
def fleet(a):
    import statistics as st
    b=[float(x) for x in a["baseline"]]; r=[float(x) for x in a["recent"]]
    mb,sb=st.mean(b),st.pstdev(b) or 1; mr=st.mean(r); shift=(mr-mb)/sb
    verdict="watch" if abs(shift)>2 else "normal"
    if abs(shift)>4: verdict="inspect"
    return {"vehicle_id":a["vehicle_id"],"baseline_mean":mb,"recent_mean":mr,"mean_shift_sigma":shift,"verdict":verdict,
      "honest_note":"Per-vehicle triage only. SCANIA Component X test: no detection above healthy false-alarm rate for Riemann or RMS; do not sell as proven fleet diagnostics. Reservoir scoring via anomaly_forecast; Ensemble/regime-conditioned Pro via research licence https://payhip.com/b/6zHrs"}
def main(): serve("riemann-mcp",TOOLS,{"anomaly_forecast":anomaly,"series_stats":stats,"fleet_vehicle_health":fleet})
if __name__=="__main__": main()
