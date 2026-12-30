import json
def render(row,renderer):
 from training.renderer import TrainOnWhat
 from training.renderer.glm5 import ToolCall
 msgs=[dict(m) for m in row['messages']]
 if 'astra_bash' in row:
  msgs[-1]['tool_calls']=[ToolCall(function=ToolCall.FunctionBody(name='bash',arguments=json.dumps(dict(command=row['astra_bash']))))]
 x,w=renderer.build_supervised_example(msgs,train_on_what=TrainOnWhat.LAST_ASSISTANT_TURN)
 ids=x.to_ints()
 k=next(i for i,v in enumerate(w) if v>0)
 tok=renderer.tokenizer
 assert tok.decode(ids[:k]).endswith('<think>')
 stop=list(tok.encode('</think>',add_special_tokens=False))
 assert ids[k:k+len(stop)]==stop
 w=w.clone() if hasattr(w,'clone') else w.copy()
 w[k:k+len(stop)]=0
 assert not any(w[:k+len(stop)]) and sum(w)>0 and len(ids)<=16384
 if 'astra_bash' in row:assert '<tool_call>bash' in tok.decode(ids[k:])
 return x,w
