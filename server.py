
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
def main(): serve("riemann-mcp",TOOLS,{"anomaly_forecast":anomaly,"series_stats":stats})
if __name__=="__main__": main()
