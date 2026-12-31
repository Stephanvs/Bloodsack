#!/usr/bin/env python3
"""Fine ray march of exported smoke, independent of the fog slices and card composition.

First: vfx_check.main columns reference FILE
Then: python reference.py FILE --case N --steps 512
Each puff record holds centre, radius, density, green albedo, and the
six incoming green lights measured on the GPU. Thus both renderings and this
reference use the same phase law, sun, self shade and sky, and only composition differs.
"""
import argparse, json, math


def march(case, steps=512, width=17, height=23):
    puffs=case["puffs"]
    eye=(0.,3.4,case["metres"]*case["side"])
    columns=[[],[]]
    transmission=[]
    mask=[]
    for y in range(height):
        for x in range(width):
            target=((2*(x+.5)/width-1)*3.15*case["side"],3.4+(1-2*(y+.5)/height)*4.2,0.)
            direction=[target[k]-eye[k] for k in range(3)]
            length=math.sqrt(sum(v*v for v in direction));direction=[v/length for v in direction]
            hits=[]
            for p in puffs:
                to=[p[k]-eye[k] for k in range(3)]
                along=sum(to[k]*direction[k] for k in range(3))
                side2=max(sum(v*v for v in to)-along*along,0.)
                r2=p[3]*p[3]
                if side2>=r2:continue
                half=math.sqrt(r2-side2)
                if along+half<=0:continue
                hits.append((max(along-half,0.),along+half,along,side2,r2,p[4],p[5]*p[6]))
            if not hits:transmission.append(1.);continue
            near=min(h[0] for h in hits);far=max(h[1] for h in hits);ds=(far-near)/steps
            sigma=[0.]*steps;source=[0.]*steps
            for enter,leave,along,side2,r2,density,light in hits:
                first=max(int((enter-near)/ds-.5),0);last=min(int((leave-near)/ds+.5)+1,steps)
                for j in range(first,last):
                    d=near+(j+.5)*ds-along
                    weight=max(1-(side2+d*d)/r2,0.)**2*density
                    sigma[j]+=weight;source[j]+=weight*light
            through=1.;value=0.
            for thick,light in zip(sigma,source):
                left=math.exp(-thick*ds)
                if thick>0:value+=through*(1-left)*light/thick
                through*=left
            transmission.append(through)
            if through<=.05:columns[0 if x<width/2 else 1].append(value)
            if through<=.01:mask.append([x,y])
    sides=[sum(v)/len(v) if v else 0. for v in columns]
    return {"metres":case["metres"],"side":case["side"],"steps":steps,"rays":width*height,
            "bright":max(sides),"dark":min(sides),"through":sum(transmission)/len(transmission),"opaque":[len(v) for v in columns],"mask":mask}


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file");parser.add_argument("--case",type=int);parser.add_argument("--steps",type=int,default=512)
    parser.add_argument("--width",type=int,default=17);parser.add_argument("--height",type=int,default=23)
    args=parser.parse_args()
    cases=json.load(open(args.file))
    for i,c in enumerate(cases):
        if args.case is None or args.case==i:print(json.dumps(march(c,args.steps,args.width,args.height)),flush=True)
