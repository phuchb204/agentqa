"""Behavioral regression tests for routing, labels, semantics and reproducibility.

Run: python scripts/test_quality.py
All temporary renders stay in TemporaryDirectory; inputs/examples are read-only.
"""
import copy
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from vpdraw import build,lint,relayout,clean_resolved
from vp.geom import Box,ortho,simplify
from vp.routing import route_all,segment_hits,marker_guards
from vp.canvas import Canvas,text_width,wrap_text
from vp.usecase import fit_ellipse
from vp.quality import diagnostics
from vp.jumps import render_line_jumps
from vp.style import finish_poly

ROOT=Path(__file__).resolve().parent.parent


class QualityTests(unittest.TestCase):
    def test_free_ports_align_on_vertical_and_horizontal_facing_edges(self):
        for boxes in ({'a':Box(0,0,180,80),'b':Box(10,260,120,100)},
                      {'a':Box(0,0,80,180),'b':Box(260,10,100,120)}):
            with self.subTest(boxes=boxes):
                pts=route_all(boxes,[{'from':'a','to':'b'}])[0]
                self.assertEqual(len(pts),2)
                self.assertOrthogonal(pts)

    def test_bidirectional_chain_has_two_continuous_straight_tracks(self):
        boxes={str(i):Box(0,i*150,w,40) for i,w in enumerate((180,260,220,320))}
        edges=[{'from':str(i),'to':str(i+1)} for i in range(3)]
        edges.extend({'from':str(i+1),'to':str(i)} for i in range(3))
        routes=route_all(boxes,edges)
        self.assertTrue(all(len(p)==2 for p in routes))
        for pts in routes[:3]:self.assertAlmostEqual(pts[0][0],routes[0][0][0])
        for pts in routes[3:]:self.assertAlmostEqual(pts[0][0],routes[3][0][0])
        self.assertNotEqual(routes[0][0][0],routes[3][0][0])

    def test_alignment_preserves_explicit_ports_and_waypoints(self):
        boxes={'a':Box(0,0,180,40),'b':Box(0,200,280,40)}
        edge={'from':'a','to':'b','from_side':'bottom','to_side':'top',
              'from_t':.2,'to_t':.8,'via':[[0,100]]}
        pts=route_all(boxes,[edge])[0]
        self.assertEqual(pts[0],boxes['a'].side_point('bottom',.2))
        self.assertEqual(pts[-1],boxes['b'].side_point('top',.8))
        self.assertIn((0,100),pts)

    def test_aligned_ports_still_detour_around_an_obstacle(self):
        boxes={'a':Box(0,0,180,40),'b':Box(0,260,280,40),'c':Box(0,130,60,60)}
        pts=route_all(boxes,[{'from':'a','to':'b'}])[0]
        self.assertGreater(len(pts),2)
        self.assertFalse(any(segment_hits(p,q,(-30,100,30,160)) for p,q in zip(pts,pts[1:])))

    def assertOrthogonal(self,pts):
        self.assertGreaterEqual(len(pts),2)
        for p,q in zip(pts,pts[1:]):
            self.assertGreater(math.dist(p,q),1e-6)
            self.assertTrue(abs(p[0]-q[0])<1e-6 or abs(p[1]-q[1])<1e-6,(p,q))

    def test_waypoints_are_orthogonal_and_preserved(self):
        via=[(100,200),(300,200)]
        pts=ortho(Box(100,100,90,50),Box(400,300,90,50),'bottom','left',via=via)
        self.assertOrthogonal(pts)
        for point in via:
            self.assertTrue(any(abs(math.dist(p,point)+math.dist(point,q)-math.dist(p,q))<1e-6 for p,q in zip(pts,pts[1:])))

    def test_ellipse_ports_are_on_outline(self):
        box=Box(100,100,120,60,'ellipse')
        for side in ('left','right','top','bottom'):
            for t in (.1,.5,.9):
                x,y=box.side_point(side,t)
                self.assertAlmostEqual(((x-100)/60)**2+((y-100)/30)**2,1)

    def test_invalid_port_rejected(self):
        with self.assertRaises(ValueError): Box(0,0,90,50).side_point('left',1.2)
        with self.assertRaises(ValueError): Box(0,0,90,50).side_point('diagonal')

    def test_pinned_self_loop_uses_requested_sides(self):
        box=Box(0,0,90,50)
        pts=route_all({'a':box},[{'from':'a','to':'a','from_side':'left','to_side':'left','from_t':.2,'to_t':.8}])[0]
        self.assertEqual(pts[0],box.side_point('left',.2))
        self.assertEqual(pts[-1],box.side_point('left',.8))
        self.assertOrthogonal(pts)

    def test_router_avoids_unrelated_box(self):
        boxes={'a':Box(0,0,90,50),'obstacle':Box(170,0,90,100),'b':Box(350,0,90,50)}
        pts=route_all(boxes,[{'from':'a','to':'b'}])[0]
        self.assertOrthogonal(pts)
        ob=boxes['obstacle']
        self.assertFalse(any(segment_hits(p,q,(ob.x1,ob.y1,ob.x2,ob.y2)) for p,q in zip(pts,pts[1:])))

    def test_router_honors_explicit_sides_and_waypoints(self):
        boxes={'a':Box(0,0,90,50),'b':Box(350,200,90,50)}
        via=[(160,-70)]
        pts=route_all(boxes,[{'from':'a','to':'b','from_side':'top','to_side':'left','via':via}])[0]
        self.assertOrthogonal(pts)
        self.assertEqual(pts[0],boxes['a'].side_point('top'))
        self.assertEqual(pts[-1],boxes['b'].side_point('left'))
        self.assertTrue(any(abs(math.dist(p,via[0])+math.dist(via[0],q)-math.dist(p,q))<1e-5 for p,q in zip(pts,pts[1:])))

    def test_self_loop_avoids_neighbour(self):
        boxes={'a':Box(0,0,90,50),'b':Box(110,0,90,90)}
        pts=route_all(boxes,[{'from':'a','to':'a'}])[0]
        self.assertOrthogonal(pts)
        self.assertFalse(any(segment_hits(p,q,(65,-45,155,45)) for p,q in zip(pts,pts[1:])))

    def test_no_automatic_turnback_stubs(self):
        pts=route_all({'a':Box(0,0,90,50),'b':Box(12,100,90,50)},[{'from':'a','to':'b'}])[0]
        for a,b,c in zip(pts,pts[1:],pts[2:]):
            u=(b[0]-a[0],b[1]-a[1]);v=(c[0]-b[0],c[1]-b[1])
            self.assertFalse(abs(u[0]*v[1]-u[1]*v[0])<1e-6 and u[0]*v[0]+u[1]*v[1]<0)

    def test_long_identifiers_wrap_without_losing_characters(self):
        for name in ['ViewCustomerRevenueStatistics 6','GDSelectStatisticsPeriod6.jsp','X'*150,'Customer6DAO.registerMembership(customer)']:
            lines=wrap_text(name,85,11)
            self.assertEqual(''.join(lines).replace(' ',''),name.replace(' ',''))
            self.assertTrue(all(text_width(line,11)<=85.01 for line in lines),lines)

    def test_usecase_text_fits_ellipse(self):
        for name in ['ViewCustomerRevenueStatistics 6','SelectStatisticsPeriod 6','ViewCustomerTransactions 6']:
            w,h,lines=fit_ellipse(name)
            for i,line in enumerate(lines):
                x=text_width(line,11)/2+3;y=abs(14*i-7*(len(lines)-1))+5.8
                self.assertLessEqual((x/(w/2))**2+(y/(h/2))**2,1,(name,line,w,h))

    def test_build_is_pure_and_deterministic(self):
        spec=json.loads((ROOT/'examples'/'class_auto.json').read_text(encoding='utf-8'))
        before=copy.deepcopy(spec)
        a,b=build(spec),build(spec)
        self.assertEqual(spec,before)
        self.assertEqual(a.to_svg(),b.to_svg())

    def test_duplicate_ids_fail_instead_of_dropping_nodes(self):
        with self.assertRaisesRegex(ValueError,'Duplicate node IDs'):
            build({'type':'class','classes':[{'id':'a','name':'One'},{'id':'a','name':'Two'}]})

    def test_bad_direction_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'direction must'):
            build({'type':'class','direction':'invalid','classes':[{'id':'a','name':'A'}]})

    def test_orthogonal_and_zero_length_errors_are_reported(self):
        c=Canvas();c.nodes={};c.edges=[('a','b',[(0,0),(10,10)])];c.orthogonal_edges={0}
        self.assertTrue(any(w.startswith('DIAGONAL:') for w in lint(c)))
        c.edges=[('a','b',[(0,0),(0,0)])]
        self.assertTrue(any(w.startswith('ZERO:') for w in lint(c)))

    def test_oblique_fans_do_not_get_crossed_by_an_orthogonal_detour(self):
        s=json.loads((ROOT/'examples'/'usecase_overview.json').read_text(encoding='utf-8'))
        self.assertFalse(lint(build(s)))

    def test_duplicate_communication_links_keep_all_messages_and_directions(self):
        spec={'type':'communication','nodes':[{'id':'a','name':'A','at':[0,0]},{'id':'b','name':'B','at':[400,0]}],
              'links':[{'a':'a','b':'b','messages':[{'text':'1: forward'}]},
                       {'a':'b','b':'a','messages':[{'text':'2: backward'}]},
                       {'a':'a','b':'a','messages':[{'text':'3: self'}]}]}
        c=build(spec)
        self.assertEqual(len(c.edges),2)
        texts=[op[3] for op in c.ops if op[0]=='text']
        for message in ['1: forward','2: backward','3: self']: self.assertEqual(texts.count(message),1)
        glyphs=[op[1] for op in c.ops if op[0]=='polygon']
        self.assertGreater(glyphs[0][0][0]-(glyphs[0][1][0]+glyphs[0][2][0])/2,0)
        self.assertLess(glyphs[1][0][0]-(glyphs[1][1][0]+glyphs[1][2][0])/2,0)
        self.assertEqual(diagnostics(c)['errors'],[])

    def test_sequence_headers_and_messages_are_registered(self):
        spec={'type':'sequence','gap':130,'participants':[{'id':str(i),'name':'CustomerRevenueStatisticsVeryLongParticipant'+str(i),'kind':'boundary'} for i in range(10)],
              'messages':[{'from':str(i),'to':str(i+1),'text':'request'} for i in range(9)]}
        c=build(spec)
        self.assertEqual(len(c.edges),9)
        self.assertEqual(diagnostics(c)['errors'],[])

    def test_crossings_and_t_junctions_are_diagnosed(self):
        for pts in [[(50,0),(50,100)],[(50,50),(50,100)]]:
            c=Canvas();c.nodes={};c.edges=[('a','b',[(0,50),(100,50)]),('c','d',pts)]
            self.assertEqual(diagnostics(c)['metrics']['crossing_pairs'],1)

    def test_text_collisions_are_hard_errors(self):
        c=Canvas();c.nodes={};c.text(20,20,'first');c.text(20,20,'second')
        self.assertTrue(any(w.startswith('TEXT:') for w in lint(c)))

    def test_line_jumps_keep_crossing_diagnostics_and_dash_style(self):
        c=Canvas();c.nodes={};c.edges=[('a','b',[(0,50),(100,50)]),('c','d',[(50,0),(50,100)])]
        c.polyline(c.edges[0][2],dash=(5,3));c.polyline(c.edges[1][2])
        before=copy.deepcopy(c.edges)
        render_line_jumps(c)
        self.assertEqual(c.edges,before)
        self.assertEqual(c.line_jump_count,1)
        self.assertEqual(c.ops[-1][-1],(5,3))
        self.assertEqual(diagnostics(c)['metrics']['crossing_pairs'],1)
        with tempfile.TemporaryDirectory() as temp:
            c.to_png(str(Path(temp)/'jump.png'))
            self.assertTrue((Path(temp)/'jump.png').stat().st_size>0)

    def test_line_jumps_never_erase_semantic_markers(self):
        for marker in ('diamond_filled','diamond','hollow','filled','open'):
            for head in (False,True):
                with self.subTest(marker=marker,head=head):
                    c=Canvas();c.nodes={}
                    vertical=[(50,0),(50,100)]
                    y=90 if head else 10
                    horizontal=[(0,y),(100,y)]
                    c.edges=[('a','b',vertical),('c','d',horizontal)]
                    finish_poly(c,vertical,**{('head' if head else 'tail'):marker})
                    finish_poly(c,horizontal)
                    before=copy.deepcopy(c.ops)
                    render_line_jumps(c)
                    self.assertEqual(c.line_jump_count,0)
                    self.assertEqual(c.ops,before)
                    self.assertEqual(diagnostics(c)['metrics']['crossing_pairs'],1)

    def test_gap_eraser_clearance_includes_nearby_third_edge_marker(self):
        c=Canvas();c.nodes={}
        c.edges=[('a','b',[(0,23),(100,23)]),('c','d',[(50,-30),(50,100)])]
        for a,b,pts in c.edges:finish_poly(c,pts)
        # The marker ends at y=20; an eraser at y=23 would cut its tip.
        finish_poly(c,[(50,0),(50,100)],tail='diamond_filled')
        render_line_jumps(c)
        self.assertEqual(c.line_jump_count,0)

    def test_router_keeps_unrelated_edge_out_of_composition_marker(self):
        boxes={'a':Box(0,0,90,40),'b':Box(0,220,90,40),
               'c':Box(-180,32,90,40),'d':Box(180,32,90,40)}
        edges=[{'from':'a','to':'b','type':'composition','from_side':'bottom','to_side':'top'},
               {'from':'c','to':'d','type':'assoc','from_side':'right','to_side':'left'}]
        for order in (edges,list(reversed(edges))):
            with self.subTest(order=order[0]['type']):
                routes=route_all(boxes,copy.deepcopy(order))
                index=next(i for i,e in enumerate(order) if e['type']=='composition')
                other=routes[1-index]
                self.assertFalse(any(segment_hits(p,q,guard)
                    for guard in marker_guards(order[index],routes[index])
                    for p,q in zip(other,other[1:])))

    def test_timing_messages_are_registered(self):
        s=json.loads((ROOT/'examples'/'timing_request.json').read_text(encoding='utf-8'))
        self.assertEqual(len(build(s).edges),len(s.get('messages',[])))

    def test_automatic_communication_avoids_its_own_names(self):
        s={'type':'communication','nodes':[{'id':'a','name':'Customer','kind':'actor','at':[0,0]},
             {'id':'b','name':'RegistrationBoundary','kind':'boundary','at':[0,220]}],
           'links':[{'a':'a','b':'b','messages':[{'text':'1: submit'}]}]}
        self.assertFalse(lint(build(s)))

    def test_explicit_shared_inheritance_is_not_an_independent_overlap(self):
        s={'type':'class','classes':[{'id':'p','name':'Parent','at':[200,0]},{'id':'a','name':'A','at':[0,200]},{'id':'b','name':'B','at':[400,200]}],
           'relations':[{'from':'a','to':'p','type':'generalize'},{'from':'b','to':'p','type':'generalize'}]}
        c=build(s)
        self.assertEqual(len(c.edges),2)
        self.assertEqual(diagnostics(c)['metrics']['unintentional_overlap_pairs'],0)
        self.assertEqual(diagnostics(c)['metrics']['crossing_pairs'],0)

    def test_relayout_preserves_semantics_and_many_to_many_definition(self):
        s={'type':'erd','tables':[{'id':'a','name':'A','at':[0,0],'columns':[{'name':'id','pk':True}]},{'id':'b','name':'B','at':[10,0],'columns':[{'name':'id','pk':True}]}],
           'relations':[{'from':'a','to':'b','type':'many_to_many','via':{'id':'join','name':'Join','columns':[{'name':'value'}]}}]}
        r=relayout(s)
        self.assertEqual(r['relations'],s['relations'])
        self.assertNotIn('at',r['tables'][0]);self.assertIn('at',s['tables'][0])

    def test_resolved_spec_roundtrip(self):
        s=json.loads((ROOT/'examples'/'class_auto.json').read_text(encoding='utf-8'))
        c=build(s);resolved=clean_resolved(c.resolved_spec);resolved['layout']='manual'
        self.assertEqual(c.to_svg(),build(resolved).to_svg())

    def test_native_engine_works_without_graphviz(self):
        s={'type':'erd','layout':'auto','tables':[{'id':str(i),'name':'Table'+str(i),'columns':[{'name':'id','type':'integer','pk':True}]} for i in range(10)],'relations':[]}
        with patch('vpdraw.shutil.which',return_value=None): c=build(s)
        self.assertEqual(len(c.nodes),10)
        self.assertFalse(lint(c))

    def test_example_suite_has_no_hard_errors(self):
        for p in sorted((ROOT/'examples').glob('*.json')):
            with self.subTest(example=p.name):
                c=build(json.loads(p.read_text(encoding='utf-8')))
                hard=[w for w in lint(c) if not w.startswith(('CROSSING:','SHARED:'))]
                self.assertEqual(hard,[])

    def test_cli_strict_reports_failure_without_hiding_artifact(self):
        spec={'type':'class','classes':[{'id':'a','name':'A','at':[0,0]},{'id':'b','name':'B','at':[0,0]}],
              'relations':[{'from':'a','to':'b','route':'straight'}]}
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);(p/'spec.json').write_text(json.dumps(spec),encoding='utf-8')
            r=subprocess.run([sys.executable,str(ROOT/'scripts'/'vpdraw.py'),str(p/'spec.json'),str(p/'out'),'--svg','--strict','--quality-json',str(p/'quality.json')],capture_output=True,text=True)
            self.assertEqual(r.returncode,2,r.stderr)
            self.assertTrue((p/'out.svg').exists())
            self.assertTrue(json.loads((p/'quality.json').read_text(encoding='utf-8'))['errors'])


if __name__=='__main__': unittest.main(verbosity=2)
