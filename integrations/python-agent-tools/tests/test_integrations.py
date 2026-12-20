import concurrent.futures
import json
import unittest
import httpx
from agno.tools.function import FunctionCall
from pydantic_ai import Agent, models
from pydantic_ai.models.test import TestModel
from provecart_agents.crewai import create_crewai_payment_tool
from provecart_agents.agno import create_agno_payment_tool
from provecart_agents.pydantic_ai import create_pydantic_payment_tool

models.ALLOW_MODEL_REQUESTS=False

def fixture(verdict="MATCH", unavailable=False, bad_binding=False, bad_quote=False, capture_error=False, changed=False, bad_response=False):
    stats={"checks":0,"captures":0,"bound":False}
    items=[{"productId":"shirt","name":"Blue cotton shirt","quantity":1,"unit_price":25}]
    def snapshot(): return {"merchant":"fixture.invalid","sessionId":"synthetic-session","items":items}
    def checkout(_): return {"sessionId":"synthetic-session","merchant":{"name":"Fixture","domain":"fixture.invalid"},
        "items":items,"currency":"USD","total_price":26 if bad_quote else 25,"tax":0,"shipping":0,"fees":0}
    def bind(data):
        assert data["cartHash"]=="fixture-hash" and data["verdictToken"]=="fixture-token"
        stats["bound"]=not bad_binding
        return not bad_binding
    def capture():
        assert stats["bound"]
        stats["bound"]=False
        stats["captures"]+=1
        if capture_error: raise RuntimeError("synthetic uncertain payment")
        return "fixture-paid"
    def check(request):
        stats["checks"]+=1
        assert request.url == "https://api.provecart.com/verify"
        assert request.headers["X-API-Key"]=="fixture-key"
        body=json.loads(request.content)
        assert body["total_price"]==25 and body["mandate_id"]=="fixture-mandate"
        if unavailable: raise httpx.ConnectError("synthetic outage")
        if changed: items[0]["quantity"]=2
        if bad_response: return httpx.Response(200,json={"verdict":"MATCH"})
        return httpx.Response(200,json={"verdict":verdict,"record_id":"fixture-record","cart_hash":"fixture-hash",
            "verdict_token":"fixture-token","corrections":[]})
    config=dict(api_key="fixture-key",mandate_id="fixture-mandate",get_snapshot=snapshot,get_checkout=checkout,
                bind_match=bind,capture_bound_hold=capture,transport=httpx.MockTransport(check))
    return config,stats

adapters=[
 ("CrewAI",create_crewai_payment_tool,lambda t,args:t.run(**args)),
 ("Agno",create_agno_payment_tool,lambda t,args:FunctionCall(function=t,arguments=args).execute()),
 ("PydanticAI",create_pydantic_payment_tool,lambda t,args:t.function(**args))
]

def test_case(label,make,invoke,case):
    def method(self):
        opts=case.get("opts",{})
        cfg,stats=fixture(**opts);tool=make(**cfg)
        def run(args=None): return invoke(tool,args or {})
        if case.get("extra"):
            try: run({"amount":1})
            except (TypeError,ValueError): pass
        elif case.get("concurrent"):
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
                list(ex.map(lambda _:run(),range(2)))
        else:
            run()
            if case.get("replay"): run()
        self.assertEqual(stats["captures"],case["captures"])
        self.assertEqual(stats["checks"],case["checks"])
    return method

class IntegrationTests(unittest.TestCase): pass
cases={
 "match":{"captures":1,"checks":1},
 "block":{"captures":0,"checks":1,"opts":{"verdict":"BLOCK"}},
 "review":{"captures":0,"checks":1,"opts":{"verdict":"REVIEW"}},
 "unavailable":{"captures":0,"checks":1,"opts":{"unavailable":True}},
 "bad_binding":{"captures":0,"checks":1,"opts":{"bad_binding":True}},
 "unreconciled_quote":{"captures":0,"checks":0,"opts":{"bad_quote":True}},
 "changed_quote":{"captures":0,"checks":1,"opts":{"changed":True}},
 "malformed_verdict":{"captures":0,"checks":1,"opts":{"bad_response":True}},
 "replay":{"captures":1,"checks":1,"replay":True},
 "extra_arguments":{"captures":0,"checks":0,"extra":True},
 "uncertain_capture":{"captures":1,"checks":1,"replay":True,"opts":{"capture_error":True}},
 "concurrent":{"captures":1,"checks":1,"concurrent":True}
}
for name,make,invoke in adapters:
    for case,opts in cases.items():
        setattr(IntegrationTests,f"test_{name}_{case}",test_case(name,make,invoke,opts))

class AgentRuntimeTests(unittest.TestCase):
    def test_actual_pydantic_agent_match(self):
        cfg,stats=fixture()
        a=Agent(TestModel(call_tools=["submit_payment"]),tools=[create_pydantic_payment_tool(**cfg)])
        a.run_sync("Synthetic checkout fixture")
        self.assertEqual(stats["captures"],1)
        self.assertEqual(stats["checks"],1)
    def test_actual_pydantic_agent_block(self):
        cfg,stats=fixture(verdict="BLOCK")
        a=Agent(TestModel(call_tools=["submit_payment"]),tools=[create_pydantic_payment_tool(**cfg)])
        a.run_sync("Synthetic checkout fixture")
        self.assertEqual(stats["captures"],0)
        self.assertEqual(stats["checks"],1)
if __name__=="__main__": unittest.main()
