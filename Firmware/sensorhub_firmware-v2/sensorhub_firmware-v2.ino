/*
An example firmware to run Commanduino on Arduino board equipped with SensorHub shield
*/

//Pin mappings
#include "sensorhub.h"

// Command Handler and Manager for communication
#include <CommandHandler.h>
#include <CommandManager.h>

// Basic pin operations
#include <CommandDigitalRead.h>
#include <CommandDigitalWrite.h>
#include <CommandAnalogRead.h>
#include <CommandAnalogWrite.h>

// I2C multiplexer
#include <CommandPCA9548A.h>

//Pressure sensor library
#include <CommandBME280.h>

// Multiplexer address on the SensorHub
#define MUX_I2C_ADDR 0x70

// CommandManager object for device registration
CommandManager cmdMgr;

// MOSFETs with PWM control
CommandAnalogWrite CH1(MOSFET_CH1);
CommandAnalogWrite CH2(MOSFET_CH2);
CommandAnalogWrite CH3(MOSFET_CH3);
CommandAnalogWrite CH4(MOSFET_CH4);
CommandAnalogWrite CH5(MOSFET_CH5);
CommandAnalogWrite CH6(MOSFET_CH6);
CommandAnalogWrite CH7(MOSFET_CH7);
CommandAnalogWrite CH8(MOSFET_CH8);
CommandAnalogWrite CH9(MOSFET_CH9);
CommandAnalogWrite CH10(MOSFET_CH10);
CommandAnalogWrite CH11(MOSFET_CH11);
CommandAnalogWrite CH12(MOSFET_CH12);

// PCA9548A I2C multiplexer
CommandPCA9548A MUX(MUX_I2C_ADDR);

// Pressure Sensor
CommandBME280 bme280;


void setup() {
    // Fire up the serial connection
    Serial.begin(115200);

    // Register all devices to the Manager
    CH1.registerToCommandManager(cmdMgr, "CH1");
    CH2.registerToCommandManager(cmdMgr, "CH2");
    CH3.registerToCommandManager(cmdMgr, "CH3");
    CH4.registerToCommandManager(cmdMgr, "CH4");
    CH5.registerToCommandManager(cmdMgr, "CH5");
    CH6.registerToCommandManager(cmdMgr, "CH6");
    CH7.registerToCommandManager(cmdMgr, "CH7");
    CH8.registerToCommandManager(cmdMgr, "CH8");
    CH9.registerToCommandManager(cmdMgr, "CH9");
    CH10.registerToCommandManager(cmdMgr, "CH10");
    CH11.registerToCommandManager(cmdMgr, "CH11");
    CH12.registerToCommandManager(cmdMgr, "CH12");
    MUX.registerToCommandManager(cmdMgr, "MUX");
    bme280.registerToCommandManager(cmdMgr, "BME280");
    // Start the manager
    cmdMgr.init();
}

void loop() {
    // Update endlessly
    cmdMgr.update();
}
