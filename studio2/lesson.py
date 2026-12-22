"""Bounded fact cards. Unknown questions need a reviewed script, not guessed answers."""
import json,math,hashlib,subprocess
from pathlib import Path
from speech import HERE

ASTRO='https://raw.githubusercontent.com/astropy/astropy/main/astropy/'
CARDS={
'gravity':('https://www.nasa.gov/learning-resources/for-kids-and-students/what-is-microgravity-grades-5-8/',[
('globe',"What if Earth's gravity vanished for five seconds?"),
('spin',"Suppose our planet keeps spinning."),
('gap',"At the equator you'd rise about forty-two centimeters."),
('park',"You wouldn't fly into space."),
('scale',"For a moment your weight would vanish, but your mass wouldn't change."),
('path',"At the equator you travel roughly four hundred and sixty-five meters every second."),
('coast',"With no gravity, your motion continues along a straight line while the surface curves away."),
('water',"Water would keep moving too. Surface tension can still pull drops into round shapes."),
('return',"When gravity returns, you fall back to Earth."),
('globe',"This is a thought experiment, not a prediction. Real gravity cannot just switch off."),
('park',"The estimate assumes rigid ground and ignores air resistance and other forces."),
('spin',"Near the poles, rotation moves you much more slowly. Your gap there would be smaller."),
('scale',"The reading on a scale measures how hard you press on it."),
('coast',"Moving upward at the start would change the outcome. Here we start at rest on the surface."),
('water',"Earth would not lose all its oceans in a mere five seconds.")]),
'water':('https://www.usgs.gov/special-topics/water-science-school/science/surface-tension-and-water',[
('water','Why do tiny drops look round?'),
('lab','Water molecules attract each other.'),
('water','Surface tension pulls a droplet toward the shape with the smallest surface area.'),
('park','For a fixed volume, that shape is a sphere.'),
('water','Gravity, contact with a surface, and air resistance can all distort the shape.'),
('lab','On a leaf, the way water sticks to the surface matters too.'),
('forest','A waxy leaf often lets a bead of water roll away.'),
('ocean','Large drops falling through air flatten because air pushes on them.'),
('lab','Detergents can lower the surface tension of water.'),
('water','Inside a small drop, the curved surface raises the pressure.'),
('lab','An experiment with a dropper lets you compare drops of clean and soapy water.'),
('water','Watch from the side. Notice how the curvature changes as each drop grows.'),
('forest','Tiny insects also use surface tension to move across ponds.'),
('water','The surface can deform under their feet without breaking.')]),
'heart':('https://www.nhlbi.nih.gov/health/heart/how-heart-works',[
('hospital','What keeps your blood moving?'),
('anatomy','Your heart is a muscular pump.'),
('anatomy','Its right side sends blood to the lungs to pick up oxygen.'),
('anatomy','Blood returns to the left side of the heart.'),
('park','From there it travels to tissues throughout your body.'),
('anatomy','One-way valves help keep blood moving in the right direction.'),
('hospital','The heart has four chambers. The upper two are called atria.'),
('anatomy','The lower chambers are ventricles. They pump blood out.'),
('park','When muscles work harder, they need more oxygen.'),
('hospital','Your heart can speed up to deliver more blood.'),
('anatomy','An electrical signal coordinates the contractions of the heart.'),
('hospital','Your pulse is a pressure wave moving through your arteries.'),
('park','You can feel that rhythm at the wrist.'),
('anatomy','The blood returns through veins, completing the circuit.')])}

def research(out,topic,duration,online=False):
    if 'ballpoint' in topic.lower():
        if duration!=15:raise ValueError('Choose 15 seconds for the ballpoint lesson')
        report=dict(topic=topic,card='ballpoint',scope='Mechanical model. No live literature retrieval.',
            assumptions='Ball rolling without slip during straight stroke. Ink film and clearances exaggerated. The cutaway, rotating highlights and flow tracers are explanatory graphics. No fluid simulation.',
            principle='A ball retained in a socket takes ink from the supply and transfers it to the writing surface as it turns.',
            radius_scene_units=.5,angle_radians_per_unit=2.)
        (out/'Research.json').write_text(json.dumps(report,indent=2))
        return json.loads((HERE/'ballpoint.json').read_text())
    key=next((k for k in CARDS if k in topic.lower()),None)
    if not key:raise ValueError('Reviewed lessons cover gravity, water, heart and ballpoint (15 seconds). Use story mode for other reviewed scripts.')
    url,lines=CARDS[key]
    report=dict(topic=topic,card=key,source=url,scope='Curated card. No live general fact checking.')
    if key=='gravity':
        radius=6378100.;omega=1.00273781191135448*math.tau/86400
        speed=omega*radius
        gap=math.hypot(radius,5*speed)-radius
        assert round(speed)==465 and round(gap*100)==42
        report.update(radius_m=radius,sidereal_speed_rad_s=omega,speed_m_s=speed,radial_gap_m=gap,
             assumptions='Initially stationary on equator, rigid rotating Earth, no air or other forces, negligible change in Earth orbit. Gap measured radially above surface. Time compressed in graphics.',
             sources=[ASTRO+'constants/iau2015.py',ASTRO+'coordinates/earth.py'])
        if online:
            report['checked']=[]
            for link,expected in zip(report['sources'],['6.3781e6','1.002_737_811_911_354_48']):
                src=subprocess.check_output(['curl','-fsSL','--max-time','20',link])
                if expected not in src.decode():raise ValueError('Earth constants require review')
                report['checked'].append(hashlib.sha256(src).hexdigest())
        if duration==30:lines=json.loads((HERE/'gravity.json').read_text())
    (out/'Research.json').write_text(json.dumps(report,indent=2))
    if key=='gravity' and duration==30:return lines
    target=duration*2.35
    result=[]
    for row in lines:
        if sum(len(x[1].split()) for x in result)+len(row[1].split())>target*1.13:break
        result.append(row)
    return result

def select(text,i):
    text=text.lower()
    for group,terms in {'underwater':'underwater reef fish','ocean':'ocean sea','water':'water splash lake','globe':'planet space globe','spin':'spin earth equator',
                        'bedroom':'bed house bedroom home','hospital':'hospital doctor','anatomy':'heart rib organ lung skeleton','lab':'laboratory lab',
                        'forest':'tree forest wood mountain','historical':'ancient history monument','vehicle':'car street road',
                        'aircraft':'plane aircraft flight','scale':'weigh scale'}.items():
        if any(w in text.split() or (len(w)>=4 and w in text) for w in terms.split()):return group
    return ('park','city','park')[i%3]

def annotate(plan):
    for i,row in enumerate(plan):
        row.setdefault('kind',select(row['text'],i))
        row['motion']=next((m for m in ('walk','run','jump','sit','fall') if m in row['text'].lower()),'float')
        if row['kind']=='park' and row['motion']!='float':row['kind']='city'
