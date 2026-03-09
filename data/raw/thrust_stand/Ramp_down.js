/* //////////////// Discrete steps V2 (Descending) ////////////////

This version starts at maxVal and steps DOWN to minVal.

 ^ Motor Input
 | escInit___
 |           \__
 |              \__
 |                 \__
 |                    \__ minVal
 |                       .
 |_______________________________________> Time

///////////// User defined variables //////////// */

var escStart = 1000;     // ESC idle value [700us, 2300us] 
var minVal = 1175;       // Min. input value [700us, 2300us]
var maxVal = 1380;       // Max. input value [700us, 2300us]

// step parameters
var params = {
    steps_qty: 20,
    settlingTime_s: 3,
    cooldownTime_s: 0,
    cooldownThrottle_us: 1175,
    cooldownMinThrottle: 1500,
    max_slew_rate_us_per_s: 50
};
   
var samplesAvg = 1;
var repeat = 1;
var filePrefix = "StepsTestV3_descend";

var rawSamplesPerStep = 1000;
var rawSampleDelay_s   = 0;

///////////////// Beginning of the script //////////////////

//Start new file
rcb.files.newLogFile({prefix: filePrefix});

//Tare the load cells
rcb.sensors.tareLoadCells(initESC);

//Turn off console spam
rcb.console.setVerbose(false);

//Arms the ESC
function initESC(){
    rcb.console.print("Initializing ESC...");
    rcb.output.set("esc", escStart);
    rcb.wait(startSteps, 4);
}

//Start steps
function startSteps(){
    takeSample(ramp);
}

// Records a sample to CSV file
function takeSample(callback){
    rcb.sensors.read(function (result){
        rcb.files.newLogEntry(result, callback);
    }, samplesAvg);
}

function collectRaw(n, done){
  if (n <= 0) { done(); return; }
  rcb.sensors.read(function (result){
    rcb.files.newLogEntry(result, function(){
      if (rawSampleDelay_s > 0)
        rcb.wait(function(){ collectRaw(n-1, done); }, rawSampleDelay_s);
      else
        collectRaw(n-1, done);
    });
  }, 1);
}

// Start the descending ramp
function ramp(){
    rcb.output.steps2("esc", maxVal, minVal, stepFct, finish, params);
}

// Executed at each step
function stepFct(nextStepFct){
    collectRaw(rawSamplesPerStep, nextStepFct);  
}

// Ramp back to idle
function finish(){
    var rate = params.max_slew_rate_us_per_s;
    var time = 0;

    if(rate > 0){
        time = (minVal - escStart) / rate;
        if(time < 0) time = -time;
    }

    rcb.output.ramp("esc", minVal, escStart, time, endScript);
}

// Ends or loops the script
function endScript() {
    if(--repeat > 0){
        rcb.console.overwrite("Running steps…");
        startSteps();
    }else{
        rcb.endScript();
    }
}