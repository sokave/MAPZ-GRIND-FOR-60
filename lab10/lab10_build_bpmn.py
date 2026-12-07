"""Build the BPMN 2.0 collaboration, including its diagram interchange data."""
from pathlib import Path
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
NS = {'bpmn':'http://www.omg.org/spec/BPMN/20100524/MODEL',
      'bpmndi':'http://www.omg.org/spec/BPMN/20100524/DI',
      'dc':'http://www.omg.org/spec/DD/20100524/DC',
      'di':'http://www.omg.org/spec/DD/20100524/DI',
      'xsi':'http://www.w3.org/2001/XMLSchema-instance'}
for prefix, uri in NS.items(): ET.register_namespace(prefix, uri)


def q(prefix, tag): return '{'+NS[prefix]+'}'+tag


def build():
    root = ET.Element(q('bpmn','definitions'), {'id':'library_lab10',
        'targetNamespace':'https://example.org/library/lab10','exporter':'Library model generator'})
    messages = {'request':'Запит бронювання','offer':'Умови бронювання','decision':'Рішення читача',
                'confirmation':'Бронювання підтверджено','rejected':'Відмова',
                'cancelled':'Завершення без резерву','error':'Помилка збереження',
                'work':'Збережене повідомлення до обробки','submit':'Запит до шлюзу',
                'callback':'Результат поточної спроби'}
    for key, name in messages.items(): ET.SubElement(root,q('bpmn','message'),id='msg_'+key,name=name)
    collab = ET.SubElement(root,q('bpmn','collaboration'),id='collaboration')
    pools = [('reader','Читач',None,(60,20,2840,75)),
             ('library','Сервіс бібліотеки','booking_process',(60,140,2840,610)),
             ('worker','Фоновий воркер сповіщень','worker_process',(60,800,2840,320)),
             ('gateway','Зовнішній сервіс сповіщень',None,(60,1170,2840,75))]
    pool_boxes = {}
    for key, name, proc, box in pools:
        attrs={'id':'pool_'+key,'name':name}
        if proc: attrs['processRef']=proc
        ET.SubElement(collab,q('bpmn','participant'),attrs)
        pool_boxes['pool_'+key]=box
    booking = ET.SubElement(root,q('bpmn','process'),id='booking_process',name='Бронювання примірника',isExecutable='false')
    worker = ET.SubElement(root,q('bpmn','process'),id='worker_process',name='Один запуск воркера',isExecutable='false')
    ET.SubElement(booking,q('bpmn','documentation')).text = (
        'repeatCount=0; maxRepeats=2. Commit під блокуванням повторно перевіряє право, ліміт і примірник; '
        'створює Reservation і Notification однією транзакцією. UserTask виконує читач через форму вебпорталу.')
    ET.SubElement(worker,q('bpmn','documentation')).text = (
        'Коректне збережене повідомлення; localTries=0, maxLocalTries=3. '
        'prepare виконується тільки для Queued, після нього snapshot перечитується. '
        'canStart означає Ready або RetryWait за виключного володіння обробкою; '
        'start_attempt для RetryWait виконує awaitDue перед send, включно з першим повтором нового запуску. '
        'start_attempt і submit є двома частинами однієї спроби send/dispatch, без подвійного надсилання. '
        'Один власник обробки на повідомлення; callback корелюється за id та номером спроби. '
        'DEFERRED зберігає RETRY для нового запуску; не є гарантією SENT за постійної відмови.')
    lane_set = ET.SubElement(booking,q('bpmn','laneSet'),id='booking_lanes')
    lanes={key:ET.SubElement(lane_set,q('bpmn','lane'),id='lane_'+key,name=name)
           for key,name in [('portal','Вебпортал / взаємодія з читачем'),('lending','Сервіс книговидачі')]}
    nodes, boxes, owners, definitions = {}, {}, {}, {}

    def node(proc, id_, kind, name, x,y, lane=None, message=None, timer=None,
             attached=None, direction=None):
        attrs={'id':id_,'name':name}
        if direction: attrs['gatewayDirection']=direction
        if attached: attrs.update(attachedToRef=attached,cancelActivity='true')
        if kind in ('sendTask','receiveTask') and message: attrs['messageRef']='msg_'+message
        elem=ET.SubElement(proc,q('bpmn',kind),attrs)
        nodes[id_]=elem;owners[id_]=proc.get('id')
        if kind.endswith('Gateway'): w,h=50,50
        elif kind.endswith('Event'): w,h=36,36
        else: w,h=150,72
        boxes[id_]=(x,y,w,h)
        if lane: ET.SubElement(lanes[lane],q('bpmn','flowNodeRef')).text=id_
        if message and kind not in ('sendTask','receiveTask'): definitions[id_]=('message',message)
        if timer: definitions[id_]=('timer',timer)
        return elem

    B=booking;W=worker
    node(B,'start_booking','startEvent','Запит бронювання',110,520,'lending',message='request')
    node(B,'init_budget','serviceTask','Ініціалізувати бюджет повторів',190,505,'lending')
    node(B,'entry_merge','exclusiveGateway','Вхід / повтор',370,515,'lending',direction='Converging')
    node(B,'check_reader','serviceTask','Перевірити право й ліміт читача',450,505,'lending')
    node(B,'g_eligible','exclusiveGateway','Право чинне й резервів < 3?',650,515,'lending',direction='Diverging')
    node(B,'find_copy','serviceTask','Знайти доступний примірник',760,505,'lending')
    node(B,'g_available','exclusiveGateway','Є доступний примірник?',955,515,'lending',direction='Diverging')
    node(B,'offer','sendTask','Надіслати умови бронювання',1070,240,'portal',message='offer')
    node(B,'confirm','userTask','Підтвердити умови або скасувати',1240,240,'portal')
    node(B,'g_confirm','exclusiveGateway','Читач підтвердив?',1430,250,'portal',direction='Diverging')
    node(B,'commit','serviceTask','Атомарно зберегти резерв і Notification',1570,505,'lending')
    node(B,'g_commit','exclusiveGateway','Результат транзакції?',1770,515,'lending',direction='Diverging')
    node(B,'retry_choice','userTask','Обрати інший примірник або завершити',1590,230,'portal')
    node(B,'g_retry','exclusiveGateway','Повторити й repeatCount < 2?',1810,250,'portal',direction='Diverging')
    node(B,'increment','serviceTask','Збільшити repeatCount на 1',1900,650,'lending')
    node(B,'and_fork','parallelGateway','Паралельне завершення',1910,515,'lending',direction='Diverging')
    node(B,'form_confirmation','serviceTask','Сформувати підтвердження',2020,230,'portal')
    node(B,'send_confirmation','sendTask','Надіслати номер і строк резерву',2210,230,'portal',message='confirmation')
    node(B,'load_notice','serviceTask','Взяти збережене повідомлення',2020,500,'lending')
    node(B,'wake_worker','sendTask','Передати збережене завдання воркеру',2210,500,'lending',message='work')
    node(B,'and_join','parallelGateway','Обидві локальні гілки завершені',2430,515,'lending',direction='Converging')
    node(B,'end_booking','endEvent','Бронювання завершено',2540,520,'lending')
    node(B,'end_rejected','endEvent','Відмова: читача повідомлено',880,675,'lending',message='rejected')
    node(B,'end_cancelled','endEvent','Завершено без нового резерву',1500,330,'portal',message='cancelled')
    node(B,'end_error','endEvent','Помилка: резерв не створено',1780,675,'lending',message='error')

    node(W,'start_worker','startEvent','Завдання з вихідної черги',110,930,message='work')
    node(W,'prepare','serviceTask','Захопити роботу; snapshot; підготувати Queued',200,915)
    node(W,'g_ready','exclusiveGateway','Поточна фаза дозволяє старт?',365,925,direction='Diverging')
    node(W,'end_not_ready','endEvent','NOT_READY: стан не змінюється',390,835)
    node(W,'start_attempt','serviceTask','Дочекатися строку за потреби; почати спробу',420,915)
    node(W,'submit','sendTask','Надіслати поточну спробу шлюзу',630,915,message='submit')
    node(W,'await_result','receiveTask','Дочекатися поточного результату',840,915,message='callback')
    node(W,'timeout','boundaryEvent','Тайм-аут 30 с',960,969,timer=('timeDuration','PT30S'),attached='await_result')
    node(W,'g_result','exclusiveGateway','Сервіс прийняв?',1060,925,direction='Diverging')
    node(W,'record_success','serviceTask','Зафіксувати SENT',1180,855)
    node(W,'end_sent','endEvent','Повідомлення прийнято сервісом',1380,875)
    node(W,'failure_merge','exclusiveGateway','Відмова або тайм-аут',1160,1015,direction='Converging')
    node(W,'record_failure','serviceTask','Зафіксувати RETRY; retryAt = now + 5 хв',1260,1004)
    node(W,'g_budget','exclusiveGateway','localTries < 3?',1450,1015,direction='Diverging')
    node(W,'retry_timer','intermediateCatchEvent','Дочекатися retryAt',1610,1023,timer=('timeDate','${retryAt}'))
    node(W,'end_deferred','endEvent','DEFERRED: запис залишається в черзі',1660,900)

    flows=[]
    def flow(proc,id_,a,b,name='',condition=None,default=False,route=None):
        assert owners[a]==owners[b]==proc.get('id')
        attrs={'id':id_,'sourceRef':a,'targetRef':b}
        if name: attrs['name']=name
        element=ET.SubElement(proc,q('bpmn','sequenceFlow'),attrs)
        if condition:
            expr=ET.SubElement(element,q('bpmn','conditionExpression'),{q('xsi','type'):'bpmn:tFormalExpression'})
            expr.text=condition
        if default: nodes[a].set('default',id_)
        flows.append((id_,a,b,route))
    f=lambda i,a,b,**kw:flow(B,i,a,b,**kw)
    f('f_start','start_booking','init_budget');f('f_init','init_budget','entry_merge')
    f('f_entry','entry_merge','check_reader');f('f_check','check_reader','g_eligible')
    f('f_eligible_yes','g_eligible','find_copy',name='так',condition='eligible')
    f('f_eligible_no','g_eligible','end_rejected',name='ні',default=True)
    f('f_find','find_copy','g_available')
    f('f_available_yes','g_available','offer',name='так',condition='available')
    f('f_available_no','g_available','end_rejected',name='ні',default=True)
    f('f_offer','offer','confirm');f('f_confirm_input','confirm','g_confirm')
    f('f_confirm_yes','g_confirm','commit',name='так',condition='confirmed')
    f('f_confirm_no','g_confirm','end_cancelled',name='ні',default=True)
    f('f_commit','commit','g_commit')
    f('f_commit_saved','g_commit','and_fork',name='SAVED',condition="commitResult = 'SAVED'")
    f('f_commit_conflict','g_commit','retry_choice',name='CONFLICT',condition="commitResult = 'CONFLICT'")
    f('f_commit_denied','g_commit','end_rejected',name='DENIED',condition="commitResult = 'DENIED'")
    f('f_commit_error','g_commit','end_error',name='ERROR',default=True)
    f('f_retry_input','retry_choice','g_retry')
    f('f_retry_yes','g_retry','increment',name='так',condition='retryRequested and repeatCount < 2')
    f('f_retry_no','g_retry','end_cancelled',name='ні / ліміт',default=True)
    f('f_retry_back','increment','entry_merge',route=[(1975,722),(1975,735),(395,735),(395,565)])
    f('f_fork_ui','and_fork','form_confirmation');f('f_ui_send','form_confirmation','send_confirmation')
    f('f_ui_join','send_confirmation','and_join')
    f('f_fork_notice','and_fork','load_notice');f('f_notice_wake','load_notice','wake_worker')
    f('f_notice_join','wake_worker','and_join');f('f_join_end','and_join','end_booking')
    w=lambda i,a,b,**kw:flow(W,i,a,b,**kw)
    w('w_start','start_worker','prepare');w('w_prepare','prepare','g_ready')
    w('w_ready_yes','g_ready','start_attempt',name='так',condition='canStart')
    w('w_ready_no','g_ready','end_not_ready',name='ні',default=True)
    w('w_attempt','start_attempt','submit');w('w_submit','submit','await_result')
    w('w_receive','await_result','g_result')
    w('w_result_yes','g_result','record_success',name='так',condition='ok')
    w('w_result_no','g_result','failure_merge',name='ні',default=True)
    w('w_success_end','record_success','end_sent')
    w('w_timeout','timeout','failure_merge')
    w('w_failure_merge','failure_merge','record_failure')
    w('w_failure','record_failure','g_budget')
    w('w_budget_yes','g_budget','retry_timer',name='так',condition='localTries < 3')
    w('w_budget_no','g_budget','end_deferred',name='ні',default=True)
    w('w_retry','retry_timer','start_attempt',route=[(1628,1059),(1628,1100),(495,1100),(495,987)])

    # FlowNode incoming/outgoing precede event definitions in the BPMN XSD.
    for id_,a,b,_ in flows:
        ET.SubElement(nodes[a],q('bpmn','outgoing')).text=id_
        ET.SubElement(nodes[b],q('bpmn','incoming')).text=id_
    for elem in nodes.values():
        children=list(elem)
        children.sort(key=lambda c:0 if c.tag==q('bpmn','incoming') else 1)
        elem[:]=children
    for id_,(kind,value) in definitions.items():
        if kind=='message': ET.SubElement(nodes[id_],q('bpmn','messageEventDefinition'),id=id_+'_definition',messageRef='msg_'+value)
        else:
            form,expr=value;definition=ET.SubElement(nodes[id_],q('bpmn','timerEventDefinition'),id=id_+'_definition')
            ET.SubElement(definition,q('bpmn',form),{q('xsi','type'):'bpmn:tFormalExpression'}).text=expr
    message_flows=[('m_request','pool_reader','start_booking','request'),
      ('m_offer','offer','pool_reader','offer'),('m_decision','pool_reader','confirm','decision'),
      ('m_confirmation','send_confirmation','pool_reader','confirmation'),
      ('m_rejected','end_rejected','pool_reader','rejected'),
      ('m_cancelled','end_cancelled','pool_reader','cancelled'),
      ('m_error','end_error','pool_reader','error'),('m_work','wake_worker','start_worker','work'),
      ('m_submit','submit','pool_gateway','submit'),('m_callback','pool_gateway','await_result','callback')]
    for id_,a,b,msg in message_flows:
        ET.SubElement(collab,q('bpmn','messageFlow'),id=id_,name=messages[msg],sourceRef=a,targetRef=b,messageRef='msg_'+msg)
    diagram=ET.SubElement(root,q('bpmndi','BPMNDiagram'),id='library_diagram')
    plane=ET.SubElement(diagram,q('bpmndi','BPMNPlane'),id='library_plane',bpmnElement='collaboration')
    def shape(id_,box,horizontal=False):
        attrs={'id':id_+'_di','bpmnElement':id_}
        if horizontal: attrs['isHorizontal']='true'
        e=ET.SubElement(plane,q('bpmndi','BPMNShape'),attrs)
        x,y,w,h=box;ET.SubElement(e,q('dc','Bounds'),x=str(x),y=str(y),width=str(w),height=str(h))
    for id_,box in pool_boxes.items(): shape(id_,box,True)
    shape('lane_portal',(90,140,2810,260),True);shape('lane_lending',(90,400,2810,350),True)
    for id_,box in boxes.items(): shape(id_,box)
    all_boxes={**pool_boxes,**boxes}
    def points(a,b):
        ax,ay,aw,ah=all_boxes[a];bx,by,bw,bh=all_boxes[b]
        ac=(ax+aw/2,ay+ah/2);bc=(bx+bw/2,by+bh/2)
        if abs(ac[0]-bc[0])>=abs(ac[1]-bc[1]):
            start=(ax+aw if bc[0]>=ac[0] else ax,ac[1]);end=(bx if bc[0]>=ac[0] else bx+bw,bc[1])
            mid=(start[0]+end[0])/2;return [start,(mid,start[1]),(mid,end[1]),end]
        start=(ac[0],ay+ah if bc[1]>=ac[1] else ay);end=(bc[0],by if bc[1]>=ac[1] else by+bh)
        mid=(start[1]+end[1])/2;return [start,(start[0],mid),(end[0],mid),end]
    def edge(id_,a,b,route=None):
        e=ET.SubElement(plane,q('bpmndi','BPMNEdge'),id=id_+'_di',bpmnElement=id_)
        for x,y in route or points(a,b): ET.SubElement(e,q('di','waypoint'),x=str(x),y=str(y))
    for id_,a,b,route in flows: edge(id_,a,b,route)
    for id_,a,b,_ in message_flows: edge(id_,a,b)
    ET.indent(root,space='  ')
    ET.ElementTree(root).write(HERE/'lab10_reservation_process.bpmn',encoding='utf-8',xml_declaration=True)


if __name__=='__main__': build()
