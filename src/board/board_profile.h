#pragma once
#if !defined(REEFSWEEP_BOARD_D1_MINI) || !defined(REEFSWEEP_MOTOR_TMC2209)
#error "Select the D1 mini TMC2209 bench target."
#endif

/* Same GPIO assignments as ReefSweep 031. GPIO5 is RX, never HOME. */
#define REEF_STEPPER_STEP_GPIO 14  /* D5 */
#define REEF_STEPPER_DIR_GPIO  12  /* D6 */
#define REEF_STEPPER_ENN_GPIO  13  /* D7, low = enable */
#define REEF_TMC_UART_RX_GPIO   5  /* D1, PDN_UART */
#define REEF_TMC_UART_TX_GPIO   4  /* D2, series resistor to PDN_UART */
#define REEF_TMC_UART_BAUD  19200U
#define REEF_TMC_ADDRESS        0U
/* Check both sense resistors on the actual module before use. */
#define REEF_TMC_RSENSE_OHM 0.11f
#define REEF_TMC_RMS_MA       300U
