document.getElementById("forward").onclick=function(){

sendCmd("forward");

}

document.getElementById("backward").onclick=function(){

sendCmd("backward");

}

document.getElementById("leftbtn").onclick=function(){

sendCmd("left");

}

document.getElementById("rightbtn").onclick=function(){

sendCmd("right");

}

document.getElementById("stop").onclick=function(){

sendCmd("stop");

}

function sendCmd(cmd){

fetch("/send",{

method:"POST",

headers:{

"Content-Type":"application/json"

},

body:JSON.stringify({

command:cmd

})

});

}