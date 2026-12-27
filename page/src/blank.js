// Stand-in when the atlas or solver module is absent: plain paper, one motor.
export function createAtlas(){return{stub:true,frame(){},start(){},stop(){},home:()=>({x:0,y:0,h:260}),place:()=>({x:0,y:0,r:40}),pick:()=>null,angle:()=>0,setOpen(){},setTorque(){},describe:()=>''}}
export const designOf=null,Sizing=null,LiveField=null,motorFromAtlas=null;
