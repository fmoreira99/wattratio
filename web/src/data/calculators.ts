import type { CalculatorKey } from './gear';
import type { Lang } from '../config/site';

export interface FaqItem {
  q: string;
  a: string;
}

export interface FormulaItem {
  label: string;
  expression: string;
  note: string;
}

export interface CalculatorContent {
  key: CalculatorKey;
  icon: string;
  imageStem: string;
  imageAlt: string;
  impactBadge: string;
  category: string;
  shortTitle: string;
  title: string;
  metaTitle: string;
  metaDescription: string;
  heroSummary: string;
  cardBenefit: string;
  guideHeading: string;
  guideParagraphs: string[];
  formulas: FormulaItem[];
  tipsHeading: string;
  tips: string[];
  faqs: FaqItem[];
}

export const CALCULATORS: Record<Lang, Record<CalculatorKey, CalculatorContent>> = {
  en: {
    appliance: {
      key: 'appliance',
      icon: 'zap',
      imageStem: 'tool-appliance',
      imageAlt: 'Digital plug-in watt meter measuring home appliance electricity consumption',
      impactBadge: '15× Heating Math',
      category: 'Home Energy',
      shortTitle: 'Appliance Electricity Cost',
      title: 'Appliance Electricity Cost Calculator',
      metaTitle: 'Appliance Electricity Cost Calculator (Watts & Amps to kWh) | WattRatio',
      metaDescription:
        'Calculate exact hourly, daily, monthly, and yearly electricity cost for any home appliance using Watts or Volts × Amps × Power Factor with regional tariff presets.',
      heroSummary:
        'Convert Watts or Volts × Amps × Power Factor into accurate hourly, daily, monthly, and annual kWh and electricity bills across US, UK, Spain, Mexico, and Colombia rates.',
      cardBenefit: 'Watts or Volts × Amps × PF to exact daily, monthly & annual kWh bills.',
      guideHeading: 'How Appliance Electricity Cost Is Calculated in the Real World',
      guideParagraphs: [
        'Every electric utility bills you by the kilowatt-hour (kWh), not by raw Watts. A 1,500-watt space heater running for exactly one hour consumes 1.5 kWh. Yet many nameplate labels on older dryers, microwaves, pool pumps, and workshop tools only list Voltage (V) and Amperage (A) instead of Watts. Simply multiplying Volts by Amps gives Apparent Power (VA), which overestimates consumption for inductive motor loads unless you multiply by Power Factor (PF).',
        'Resistive heating devices like toasters, kettles, incandescent bulbs, and electric space heaters have a Power Factor near 1.00, meaning virtually every Volt-Amp becomes real billed wattage. Induction motors inside refrigerators, fans, washing machines, and compressors typically operate between 0.75 and 0.90 PF. Including Power Factor lets WattRatio mirror what your revenue utility meter actually charges.',
        'Another overlooked variable is duty cycle. A refrigerator rated at 180W does not draw 180W for 24 consecutive hours—its compressor cycles on roughly 30% to 40% of the day, so entering 8 effective hours/day produces a realistic monthly bill rather than a scary 24-hour worst case. For always-on gear like Wi-Fi routers, aquariums, or servers, use 24 hours/day and 7 days/week.',
        'Regional electricity tariffs vary dramatically: an identical 1,500W space heater running 5 hours per night costs under $41/month at the $0.18 US average, jumps above $72/month in California ($0.32/kWh), and can easily push Mexican households from CFE Básico ($2.10 MXN) into the punitive DAC tier ($6.50+ MXN/kWh). Use the one-click tariff bar above to benchmark your exact local impact before buying or running high-draw equipment.',
      ],
      formulas: [
        {
          label: 'Real Power (Watts)',
          expression: 'W = Volts × Amps × Power Factor',
          note: 'Use PF = 1.0 for heaters/resistive loads, 0.85 for motors/compressors, or enter Watts directly.',
        },
        {
          label: 'Daily Energy (kWh)',
          expression: 'Daily kWh = (Watts × Hours/Day) ÷ 1,000',
          note: 'Monthly kWh scales accurately using (Days/Week × 52 ÷ 12) = 4.333 weeks/month.',
        },
        {
          label: 'Electricity Cost',
          expression: 'Cost = kWh × Local Rate per kWh',
          note: 'Compare your appliance against common household baselines using the chart above.',
        },
      ],
      tipsHeading: 'Practical Ways to Lower High-Draw Appliance Costs',
      tips: [
        'Verify cycling appliances (fridges, dehumidifiers, space heaters) with a plug-in watt meter over 24 hours to capture real kWh rather than peak nameplate watts.',
        'Shift dishwasher, electric dryer, and EV charging cycles to off-peak Time-of-Use (TOU) hours if your utility charges tiered evening rates.',
        'Clean refrigerator condenser coils and dryer lint ducts twice a year—restricted airflow forces longer compressor and heating duty cycles.',
      ],
      faqs: [
        {
          q: 'How do I convert Amps to Watts if my appliance label does not show Watts?',
          a: 'Switch the input mode to "Volts × Amps × PF", enter your local voltage (120V in North America, 230V in Europe/UK), enter the rated Amps, and pick a Power Factor (1.0 for resistive heaters or 0.85 for motor-driven appliances).',
        },
        {
          q: 'Why does my refrigerator cost less than multiplying its nameplate Watts by 24 hours?',
          a: 'Refrigerators cycle their compressor on and off to hold internal temperature. Most modern fridges run their compressor roughly 7 to 9 hours out of every 24, consuming about 1.0 to 1.8 kWh per day.',
        },
        {
          q: 'What is a typical electricity rate in the US, UK, Spain, or Mexico?',
          a: 'Average residential rates hover around $0.18/kWh in the US ($0.32+ in California), £0.26/kWh in the UK, €0.25/kWh in Spain, $2.10 MXN in Mexico CFE Basic ($6.50+ MXN in DAC), and $900 COP in Colombia. You can also enter your exact bill rate.',
        },
        {
          q: 'Does this calculator include fixed utility service charges or taxes?',
          a: 'It calculates marginal energy consumption cost (kWh × rate). To reflect taxes and delivery fees, divide your total monthly electric bill by the total kWh consumed and enter that all-in effective rate.',
        },
      ],
    },
    ac: {
      key: 'ac',
      icon: 'wind',
      imageStem: 'tool-ac-inverter',
      imageAlt: 'Modern wall-mounted Inverter air conditioner cooling an energy-efficient room',
      impactBadge: 'Save up to 38%',
      category: 'Cooling & HVAC',
      shortTitle: 'Air Conditioner Cost',
      title: 'Air Conditioner Electricity Cost Calculator',
      metaTitle: 'Air Conditioner Cost Calculator (BTU, Inverter vs Standard) | WattRatio',
      metaDescription:
        'Estimate exact air conditioner electricity cost per 8-hour night, month, and 4-month summer. Compare Standard vs Inverter savings and +2°C Eco mode reductions.',
      heroSummary:
        'Model real AC compressor duty cycles by BTU size (5,000–24,000 BTU), Inverter vs Standard efficiency, and thermostat setting to see nightly, monthly, and 4-month summer costs.',
      cardBenefit: 'BTU presets, Inverter vs Standard savings & +2°C Eco mode bill cuts.',
      guideHeading: 'Why Air Conditioner Wattage Alone Misleads Your Summer Budget',
      guideParagraphs: [
        'Air conditioners are the single largest seasonal spike on most residential electricity bills, yet naive calculators simply multiply maximum rated wattage by hours of operation. In reality, an AC unit rarely draws 100% nameplate power continuously. Once the room reaches your target temperature, a standard fixed-speed AC shuts its compressor completely off until warmth creeps back in—creating an on/off duty cycle typically around 65% to 85% depending on setpoint and outdoor heat.',
        'Modern variable-speed Inverter air conditioners change the math dramatically. Instead of slamming on at 100% power and shutting off repeatedly, an inverter compressor smoothly throttles down to 25%–50% speed to gently hold room temperature. Because inverter systems avoid energy-hungry startup surges and operate at peak thermal efficiency at partial load, they typically cut real-world electricity consumption by 30% to 35% compared with fixed-speed window or legacy split units of identical BTU capacity.',
        'Thermostat temperature matters far more than most homeowners realize. Every 1°C (about 1.8°F) higher on your thermostat reduces cooling energy use by roughly 6% to 8%. Shifting from an icy 20°C (68°F) Cold setting to a comfortable 24°C–25°C (75°F–77°F) Balanced or Eco setting—especially paired with a low-wattage ceiling fan drawing only 30W—can trim 12% to 25% off a 4-month summer cooling bill without sacrificing sleep comfort.',
        'Use the BTU presets above (from 5,000 BTU bedroom units up to 24,000 BTU open-plan splits) or enter your exact measured watts. WattRatio computes your 8-hour overnight cost, full monthly spend, 4-month summer season total, and the exact annual savings you unlock by upgrading to an Inverter unit or raising your setpoint by +2°C.',
      ],
      formulas: [
        {
          label: 'Effective Average Draw',
          expression: 'Avg W = Rated W × Compressor Factor × Temp Factor',
          note: 'Standard fixed-speed uses ~0.78 duty factor; Inverter averages ~0.52 after initial cooldown.',
        },
        {
          label: 'Cost per 8-Hour Night',
          expression: 'Night Cost = (Avg W × 8 ÷ 1,000) × Rate',
          note: 'Ideal for budgeting bedroom AC usage during heatwaves.',
        },
        {
          label: '4-Month Summer Season',
          expression: 'Summer Cost = Monthly Cost × 4',
          note: 'Compares Standard vs Inverter annual savings and +2°C Eco thermostat savings (~14%).',
        },
      ],
      tipsHeading: 'Proven Ways to Cut Air Conditioning Bills Immediately',
      tips: [
        'Pair your AC at 25°C (77°F) with a DC ceiling fan (~20–35W): moving air makes the room feel 2°C–3°C cooler for pennies per night.',
        'Wash reusable mini-split and window filters every 30 days during summer—clogged mesh restricts airflow and raises compressor power draw.',
        'Close thermal curtains on west- and south-facing windows before noon to stop solar heat gain before the compressor has to pump it back outside.',
      ],
      faqs: [
        {
          q: 'How many Watts does a 12,000 BTU (1-ton) air conditioner actually use?',
          a: 'A standard 12,000 BTU air conditioner typically draws around 1,050W to 1,200W at full cooling load, while a high-SEER 12,000 BTU inverter unit averages roughly 550W to 750W once the room is cool.',
        },
        {
          q: 'How much does it cost to run an air conditioner all night (8 hours)?',
          a: 'At $0.18/kWh, a 12,000 BTU Inverter AC on Balanced mode typically costs about $0.85 to $1.05 per 8-hour night, whereas a fixed-speed unit on Cold mode can exceed $1.50 to $1.80 per night.',
        },
        {
          q: 'Is an Inverter air conditioner really worth the higher upfront price?',
          a: 'If you run AC 6+ hours daily for 4+ months per year—especially in high-rate areas like California, Spain, or Mexico DAC—an Inverter unit often pays back its price premium within 1 to 2 summers.',
        },
        {
          q: 'Does turning the AC off when leaving for work save money?',
          a: 'Yes. Letting indoor temperature rise while nobody is home reduces heat transfer through your walls and saves substantially more energy than the brief surge needed to cool the room back down.',
        },
      ],
    },
    powerStation: {
      key: 'powerStation',
      icon: 'battery',
      imageStem: 'tool-power-station',
      imageAlt: 'Portable LiFePO4 power station delivering backup AC and USB-C power during an outage',
      impactBadge: 'Real Inverter Loss',
      category: 'Backup Power',
      shortTitle: 'Power Station Runtime',
      title: 'Portable Power Station Runtime Calculator',
      metaTitle: 'Portable Power Station Runtime Calculator (Real Inverter Loss) | WattRatio',
      metaDescription:
        'Calculate real-world portable power station runtime with AC inverter efficiency (85%), idle draw (15-25W), LiFePO4 vs NMC usable capacity, duty cycles, and solar recharge time.',
      heroSummary:
        'Get honest blackout and camping runtime estimates that account for real AC inverter conversion loss (85%), inverter self-consumption (15–25W), device duty cycles, and solar recharge hours.',
      cardBenefit: 'Real AC vs DC efficiency, idle draw, multi-device loads & solar recharge.',
      guideHeading: 'Why Portable Power Stations Never Match the "Wh ÷ Watts" Marketing Claim',
      guideParagraphs: [
        'If you divide a 1,024Wh portable power station by a 100W AC load, basic arithmetic promises 10.24 hours of runtime. In real blackout testing, most users are surprised when the unit shuts down around 7.5 hours. Three physical losses explain the gap: usable Depth of Discharge (DoD), DC-to-AC inverter conversion efficiency, and inverter idle overhead.',
        'First, Battery Management Systems (BMS) reserve a protective buffer so cells are never over-discharged—giving roughly 90% usable capacity on modern LiFePO4 packs and ~85% on older NMC lithium-ion packs. Second, stepping low-voltage DC battery power up to 120V/230V pure sine wave AC wastes roughly 15% as heat (85% AC efficiency). Third, simply turning the AC inverter switch ON burns 15W to 25W continuously just to keep the inverter circuits energized, even with a tiny 10W Wi-Fi router plugged in.',
        'That idle overhead is why switching light loads (routers, laptops, LED lights, CPAP machines with 12V adapters) to DC/USB-C outputs is a game changer: DC-to-DC regulation operates near 94% efficiency with almost zero idle draw, often adding 25% to 45% more real runtime from the exact same battery.',
        'WattRatio also accounts for cyclic loads like a household refrigerator (e.g., 150W running with a 35% compressor duty cycle averages ~52.5W continuously, yet still demands a 3×–5× startup surge). Our multi-device load builder flags surge risks, compares marketing claims against realistic runtime, suggests a right-sized capacity tier if your target autonomy is short, and calculates wall AC versus 200W portable solar panel recharge times.',
      ],
      formulas: [
        {
          label: 'Usable Battery Energy',
          expression: 'Usable Wh = Capacity Wh × Chemistry DoD × Output Efficiency',
          note: 'LiFePO4 uses 0.90 DoD (NMC 0.85); AC mode uses 0.85 efficiency, DC/USB uses 0.94.',
        },
        {
          label: 'Real-World Runtime',
          expression: 'Hours = Usable Wh ÷ (Effective Load W + Idle Overhead W)',
          note: 'AC mode adds 15W–25W inverter idle draw based on unit size; DC/USB adds ~2W.',
        },
        {
          label: 'Solar Recharge Time (200W Panel)',
          expression: 'Sun Hours = Capacity Wh ÷ (200W × 0.75 Real-World Yield)',
          note: 'Portable panels typically harvest ~75% of STC rating (~150W average) in clear sun.',
        },
      ],
      tipsHeading: 'How to Stretch Your Power Station Runtime During an Outage',
      tips: [
        'Turn the AC inverter button completely OFF whenever you are only charging phones, laptops, or running 12V gear—otherwise idle draw drains 360–600Wh every 24 hours.',
        'Pre-chill your refrigerator and keep doors closed during blackouts; lower duty cycles can double backup duration.',
        'Check continuous AND surge wattage ratings before plugging in microwaves, kettles, sump pumps, or full-size refrigerators.',
      ],
      faqs: [
        {
          q: 'How long will a 1000Wh power station run a full-size refrigerator?',
          a: 'A modern fridge drawing ~150W at a 35% compressor duty cycle averages ~53W plus ~20W AC inverter idle draw (~73W total). On a 1,024Wh LiFePO4 station (~783Wh usable AC), expect roughly 10 to 11 hours of real-world backup.',
        },
        {
          q: 'Should I choose LiFePO4 or NMC for home blackout backup?',
          a: 'LiFePO4 (LFP) is overwhelmingly preferred for home backup and frequent camping: it offers 3,000+ charge cycles, superior thermal stability, and deeper usable capacity compared to 500–800 cycles for NMC.',
        },
        {
          q: 'Why does AC mode drain my battery so fast with a small Wi-Fi router?',
          a: 'A 12W router plus a 20W AC inverter idle overhead draws 32W total—more than half the energy goes to running the inverter itself. Using a 12V DC barrel cable cuts total draw to ~14W and more than doubles runtime.',
        },
        {
          q: 'How fast does a 200W solar panel recharge a 1,000Wh power station?',
          a: 'Under strong midday sun, a 200W portable panel delivers around 140W–160W in real conditions, needing approximately 6.5 to 7.5 peak sun hours (roughly 1.5 sunny days) for a full 0–100% recharge.',
        },
      ],
    },
    solarBattery: {
      key: 'solarBattery',
      icon: 'sun',
      imageStem: 'tool-solar-battery',
      imageAlt: 'Off-grid monocrystalline solar panels with a LiFePO4 backup battery bank and MPPT controller',
      impactBadge: 'LiFePO4 + MPPT Sizing',
      category: 'Off-Grid Solar',
      shortTitle: 'Solar & Battery Sizing',
      title: 'Solar Panel & Backup Battery Sizing Calculator',
      metaTitle: 'Solar Panel & Battery Bank Sizing Calculator (Off-Grid Wh/Ah & MPPT) | WattRatio',
      metaDescription:
        'Size your off-grid solar panels, LiFePO4 or AGM battery bank (Wh & Ah), minimum MPPT charge controller Amps, and pure sine wave inverter for 12V, 24V, or 48V systems.',
      heroSummary:
        'Engineer a balanced 12V, 24V, or 48V off-grid or backup solar system: calculate required solar array wattage, panel count, LiFePO4 vs AGM battery bank Ah, MPPT controller Amps, and pure sine wave inverter rating.',
      cardBenefit: 'Solar array W, LiFePO4 vs AGM battery Ah, MPPT Amps & inverter sizing.',
      guideHeading: 'Engineering a Reliable Off-Grid Solar & Battery Bank Step by Step',
      guideParagraphs: [
        'Sizing an off-grid solar cabin, van build, or home emergency backup starts with your Daily Energy Load in Watt-hours (Wh), not with picking random panels off the shelf. Every solar system has three interconnected bottlenecks: daily solar harvest (panels + Peak Sun Hours), energy storage for cloudy days (battery bank capacity & usable depth of discharge), and power delivery (MPPT controller amps + pure sine wave inverter headroom).',
        'Real-world solar arrays never produce their full laboratory nameplate rating all day. Wiring resistance, panel heat derating, dust, tilt angles, and inverter conversion losses mean you should multiply your daily load by roughly 1.25 to 1.30 (representing ~77%–80% overall system efficiency) before dividing by your region’s Peak Sun Hours (PSH). Notice that "Peak Sun Hours" is not total daylight hours—it is the equivalent hours of 1,000 W/m² irradiance (typically 3.0h in cloudy northern winters, 4.5h US average, and 5.5–6.0h in sunny Spain, Mexico, or Arizona).',
        'Battery chemistry drastically changes bank size. Lead-acid AGM batteries suffer severe lifespan degradation if discharged deeper than 50% (0.50 DoD), forcing you to buy twice the nominal Wh you actually plan to use. Deep-cycle LiFePO4 batteries safely deliver 80% usable capacity (0.80 DoD) day after day for 3,000+ cycles at a fraction of the weight.',
        'System voltage (12V, 24V, or 48V) directly controls copper wire thickness and MPPT controller sizing. Because Current (Amps) = Watts ÷ Volts, doubling from 12V to 24V cuts MPPT charge current in half, letting you run smaller cables and avoid oversized 100A charge controllers on arrays above 1,000W. WattRatio automatically calculates all four core specs so your components match cleanly.',
      ],
      formulas: [
        {
          label: 'Required Solar Array (W)',
          expression: 'Solar W = (Daily Wh ÷ System Eff 0.78) ÷ Peak Sun Hours',
          note: 'Accounts for heat derating, MPPT loss, cable loss, and battery round-trip efficiency.',
        },
        {
          label: 'Minimum Battery Bank (Wh & Ah)',
          expression: 'Bank Wh = (Daily Wh × Days Autonomy) ÷ (DoD × 0.88 Inv Eff)',
          note: 'DoD = 0.80 for LiFePO4, 0.50 for AGM. Divide Bank Wh by System Voltage (12/24/48V) for Ah.',
        },
        {
          label: 'Minimum MPPT Controller Rating',
          expression: 'MPPT Amps = (Solar Array W ÷ System Voltage) × 1.25 Safety Margin',
          note: 'The 1.25× NEC-style margin protects against cold-weather cloud-edge irradiance spikes.',
        },
      ],
      tipsHeading: 'Critical Off-Grid Design Tips Before Buying Hardware',
      tips: [
        'Use 12V for small loads under 1,000W, move to 24V for 1,000W–3,000W setups, and choose 48V for whole-home backup above 3,000W.',
        'Size your solar array using winter or worst-month Peak Sun Hours if you rely on off-grid power year-round.',
        'Always install DC circuit breakers or Class-T fuses close to the positive battery terminal and never undersize battery-to-inverter cables.',
      ],
      faqs: [
        {
          q: 'How many solar panels do I need for 3,000 Wh (3 kWh) per day?',
          a: 'With 4.5 Peak Sun Hours and 0.78 system efficiency, 3,000 Wh/day requires roughly 855W of solar—cleanly met by three 300W or two to three 400W monocrystalline panels.',
        },
        {
          q: 'Why does AGM require a much larger battery bank than LiFePO4?',
          a: 'AGM lead-acid batteries should only be discharged to 50% to preserve lifespan, whereas LiFePO4 safely delivers 80%+ usable capacity. That means LiFePO4 requires 37.5% less nominal Ah for the same backup runtime.',
        },
        {
          q: 'What size MPPT controller do I need for 1,200W of solar on a 24V battery?',
          a: '1,200W ÷ 24V = 50A nominal. Applying a 1.25× safety margin yields 62.5A, so a 60A–80A MPPT charge controller (or stepping up to a 48V bank with a 40A MPPT) is the safest match.',
        },
        {
          q: 'Can I use a modified sine wave inverter to save money?',
          a: 'We strongly recommend Pure Sine Wave inverters. Modified sine wave units cause buzzing, overheating, or outright failure in refrigerators, microwave ovens, variable-speed power tools, and modern Active PFC power supplies.',
        },
      ],
    },
    gamingPc: {
      key: 'gamingPc',
      icon: 'cpu',
      imageStem: 'tool-gaming-pc',
      imageAlt: 'High-performance gaming PC workstation with dual monitors and Pure Sine Wave UPS backup',
      impactBadge: '80+ Wall Draw + UPS',
      category: 'PC & Workstation',
      shortTitle: 'Gaming PC Power Cost',
      title: 'Gaming PC & Workstation Power Cost Calculator',
      metaTitle: 'Gaming PC Power Consumption & Electricity Cost Calculator (+ UPS Sizing) | WattRatio',
      metaDescription:
        'Calculate exact gaming PC and office workstation electricity cost with 80+ Bronze/Gold/Platinum PSU efficiency, multi-monitor power, 24/7 vs Sleep savings, and Pure Sine Wave UPS VA rating.',
      heroSummary:
        'Factor in real 80+ PSU wall-draw efficiency, gaming vs work/idle hours, multi-monitor setups, 24/7 vs Sleep mode savings, and recommended Pure Sine Wave UPS VA & Watts capacity.',
      cardBenefit: 'PC tiers, 80+ PSU efficiency, monitor stack, Sleep savings & UPS sizing.',
      guideHeading: 'Understanding Wall Draw, 80+ PSU Efficiency, and UPS Protection for PCs',
      guideParagraphs: [
        'Many gamers mistakenly calculate electricity costs from their Power Supply Unit (PSU) sticker—assuming an 850W PSU always draws 850W from the wall. In reality, an 850W PSU is a ceiling, not a constant load. A modern mid-range gaming PC draws around 300W–380W DC during intense 1440p/4K gaming and drops down to 55W–85W while browsing, coding, or streaming video. High-end RTX 4090/5090 builds can exceed 550W–650W DC under full GPU+CPU load.',
        'However, the electricity billed by your utility meter is AC wall draw, which is always higher than internal DC component wattage because of PSU conversion efficiency. Under typical 50% load, an 80 Plus Bronze PSU converts ~85% of wall power into DC (wasting 15% as heat), an 80 Plus Gold PSU hits ~90%, and an 80 Plus Platinum PSU achieves ~92%. To find true wall watts, divide component DC watts by PSU efficiency—for example, 450W DC on an 85% Bronze unit pulls 529W from your wall outlet.',
        'Monitors are the silent multiplier on multi-screen desks. Each 27"–32" high-refresh IPS or OLED monitor draws roughly 30W to 45W when active. Three monitors running 10 hours a day add 105W+ continuously, easily matching or exceeding an efficient office laptop or idle desktop.',
        'Leaving a gaming rig powered on 24/7 instead of using Sleep mode (~5W) wastes hundreds of kWh per year in avoidable idle draw and fan wear. Finally, because modern ATX 3.0 / 80+ gaming PSUs use Active Power Factor Correction (Active PFC), WattRatio computes both the minimum Watt rating and VA rating for a compatible Pure Sine Wave UPS so brownouts never corrupt your OS or damage drives.',
      ],
      formulas: [
        {
          label: 'AC Wall Draw (Watts)',
          expression: 'Wall W = (PC Component DC W ÷ PSU Efficiency) + (Monitors × 35W)',
          note: '80+ Bronze ≈ 0.85, Gold ≈ 0.90, Platinum ≈ 0.92 typical efficiency.',
        },
        {
          label: 'Daily Energy (kWh)',
          expression: 'Daily kWh = [(Gaming Wall W × Gaming Hrs) + (Work Wall W × Work Hrs) + (Sleep 5W × Rest Hrs)] ÷ 1,000',
          note: 'Compares your schedule directly against leaving the PC awake 24/7.',
        },
        {
          label: 'Recommended Pure Sine Wave UPS',
          expression: 'UPS W ≥ Peak Wall W × 1.25  |  UPS VA ≥ UPS W ÷ 0.65',
          note: '25% headroom ensures stable battery transfer under heavy GPU load.',
        },
      ],
      tipsHeading: 'Easy Ways to Cut PC Power Consumption Without Losing FPS',
      tips: [
        'Enable Sleep after 15 minutes of inactivity and turn monitors off after 5–10 minutes—instant wake with massive yearly savings.',
        'Undervolt your GPU slightly or cap frame rates to your monitor refresh rate (e.g., 144 FPS) to cut GPU draw by 20%–35% with zero visual loss.',
        'Use a Pure Sine Wave UPS sized at least 25% above peak PC + main monitor draw so Active PFC PSUs switch to battery cleanly.',
      ],
      faqs: [
        {
          q: 'How much electricity does a gaming PC cost per month?',
          a: 'A mid-range gaming PC (350W gaming, 70W work) with 2 monitors running 3 hours of gaming and 4 hours of work daily uses about 55–65 kWh/month—roughly $10–$12/month at $0.18/kWh, or $18–$21/month in California.',
        },
        {
          q: 'Does upgrading from an 80+ Bronze to 80+ Gold or Platinum PSU pay for itself?',
          a: 'For heavy users gaming or rendering 6+ hours daily in high-tariff regions ($0.25–$0.35/kWh), moving from Bronze to Gold/Platinum saves 5%–8% of total PC wall power while running cooler and quieter.',
        },
        {
          q: 'How much money do I save by putting my PC to sleep instead of leaving it on 24/7?',
          a: 'A desktop idling at 80W + monitors overnight wastes roughly 1.5 to 2.2 kWh every single day—costing $100 to $200+ per year unnecessarily in high-rate areas.',
        },
        {
          q: 'What UPS VA rating do I need for a high-end gaming PC?',
          a: 'A high-end rig drawing ~650W wall peak plus a monitor (~685W) needs at least an 850W–900W output UPS, which corresponds to a 1350VA–1500VA Pure Sine Wave UPS.',
        },
      ],
    },
    vampirePower: {
      key: 'vampirePower',
      icon: 'plug',
      imageStem: 'tool-vampire-power',
      imageAlt: 'Smart power strip eliminating 24/7 standby vampire electricity waste across home electronics',
      impactBadge: 'Cut 24/7 Phantom Load',
      category: 'Standby Waste Audit',
      shortTitle: 'Vampire Power Waste',
      title: 'Vampire Power (Standby Electricity) Waste Calculator',
      metaTitle: 'Vampire Power Waste Calculator (Standby Devices & Smart Strip ROI) | WattRatio',
      metaDescription:
        'Audit hidden standby electricity waste across cable boxes, consoles, TVs, soundbars, coffee makers, and chargers. See annual cost, top 3 offenders, and Smart Power Strip payback months.',
      heroSummary:
        'Audit your home’s silent 24/7 phantom loads with interactive device steppers, expose the real worst standby offenders (and debunk the 0.2W phone charger myth), and calculate Smart Strip ROI.',
      cardBenefit: 'Interactive home audit, top 3 offenders & Smart Strip ROI payback.',
      guideHeading: 'Vampire Power Exposed: Which Devices Actually Drain Your Bill (and Which Are Myths)',
      guideParagraphs: [
        '"Vampire power"—also called phantom load or standby consumption—is the continuous electricity electronics draw while switched off or sitting idle in sleep mode. Because a standby device pulls power 24 hours a day, 365 days a year (8,760 hours/year), a seemingly harmless 18-watt set-top cable box quietly burns 157.7 kWh every single year. A simple mental shortcut at $0.18/kWh: every 10 Watts of continuous 24/7 phantom load costs roughly $15.77 per year (and over $28/year in California).',
        'Not all standby devices deserve equal blame. Popular energy-saving blogs still tell people to unplug phone chargers every morning—yet modern switching USB chargers built under US DOE and EU Ecodesign regulations draw only 0.1W to 0.2W when no phone is connected. Unplugging four idle phone chargers saves barely $1.25 across an entire year! Real savings come from targeting the heavy hitters instead.',
        'The true household standby villains are legacy cable/DVR boxes (15W–28W nonstop), older espresso or drip coffee makers left on warm/ready standby (18W–30W), gaming consoles left in Instant-On / Rest Mode (10W–18W instead of 0.5W Energy Saver mode), desktop PCs idling in Sleep or hybrid mode (8W–15W), soundbars with active wireless subwoofers (6W–12W), and laser/inkjet printers waiting on Wi-Fi (5W–10W).',
        'Use the interactive stepper audit above to match the devices in your home. WattRatio tallies your total standby watts, ranks your Top 3 biggest annual offenders, and calculates the exact payback period in months if you plug your reducible entertainment and desk clusters into a Smart or Master-Controlled Power Strip (while leaving always-needed gear like your Wi-Fi router untouched).',
      ],
      formulas: [
        {
          label: 'Annual Standby Energy (kWh)',
          expression: 'Annual kWh = (Total Standby W × 8,760 hrs) ÷ 1,000',
          note: 'Every 1 Watt continuous 24/7 equals 8.76 kWh per year.',
        },
        {
          label: 'Smart Strip Reducible Savings',
          expression: 'Reducible Cost = (Controllable Standby W × 8.76) × Rate',
          note: 'Excludes always-on Wi-Fi routers so ROI payback stays 100% realistic.',
        },
        {
          label: 'Smart Power Strip Payback',
          expression: 'Payback Months = Smart Strip Cost ÷ (Reducible Annual Cost ÷ 12)',
          note: 'Most homes with a cable box, console, and desk setup pay back a $30 strip in 5–12 months.',
        },
      ],
      tipsHeading: 'Smart Standby Fixes That Take Under 5 Minutes',
      tips: [
        'Switch PlayStation / Xbox consoles from "Rest / Instant-On" mode to "Energy Saver / Shutdown" mode in system settings—saves 100+ kWh/year for free.',
        'Group TV, soundbar, subwoofer, and streaming box onto one master-controlled smart strip so turning off the TV automatically cuts the whole cluster.',
        'Do not obsess over modern 0.2W USB phone chargers—focus your effort on the Top 3 offenders highlighted in your audit results.',
      ],
      faqs: [
        {
          q: 'How much does vampire power cost the average household per year?',
          a: 'According to Lawrence Berkeley National Laboratory and DOE estimates, standby power accounts for 5% to 10% of residential electricity use—typically $75 to $200+ per year depending on local electricity rates and how many always-on boxes you own.',
        },
        {
          q: 'Do phone chargers left plugged in really waste a lot of electricity?',
          a: 'No—that is mostly an outdated myth from pre-2010 transformer bricks. Modern certified USB phone chargers draw roughly 0.1W to 0.2W idle, costing around $0.25 to $0.40 per charger per year.',
        },
        {
          q: 'Should I turn off my Wi-Fi router at night to save energy?',
          a: 'A typical 9W router costs roughly $14/year running 24/7. Turning it off for 8 hours/night only saves ~$4.70/year and interrupts smart home devices and overnight updates, so most households exclude routers from smart strips.',
        },
        {
          q: 'How fast does a smart power strip pay for itself?',
          a: 'If a smart power strip cuts 35W to 50W of controllable standby load (e.g., soundbar, console, PC peripherals, coffee maker), it saves 300–438 kWh/year and typically pays for itself in 4 to 10 months.',
        },
      ],
    },
  },
  es: {
    appliance: {
      key: 'appliance',
      icon: 'zap',
      imageStem: 'tool-appliance',
      imageAlt: 'Vatímetro digital midiendo el consumo eléctrico real de un electrodoméstico',
      impactBadge: '15× Gasto Calefacción',
      category: 'Energía en el Hogar',
      shortTitle: 'Consumo de Electrodomésticos',
      title: 'Calculadora de Consumo Eléctrico de Electrodomésticos',
      metaTitle: 'Calculadora de Consumo Eléctrico de Electrodomésticos (Vatios y Amperios a kWh) | WattRatio',
      metaDescription:
        'Calcula el costo exacto por hora, día, mes y año de cualquier electrodoméstico usando Vatios o Voltios × Amperios × Factor de Potencia con tarifas de EE. UU., España, México y Colombia.',
      heroSummary:
        'Convierte Vatios o Voltios × Amperios × Factor de Potencia en kWh y gastos reales por hora, día, mes y año con tarifas precargadas de España, México, Colombia, EE. UU. y Reino Unido.',
      cardBenefit: 'Vatios o Voltios × Amperios × FP a gasto diario, mensual y anual.',
      guideHeading: 'Cómo se Calcula el Consumo Real de un Electrodoméstico',
      guideParagraphs: [
        'Las compañías eléctricas facturan por kilovatio-hora (kWh), no por vatios instantáneos. Un calefactor de 1.500 vatios encendido durante una hora exacta consume 1,5 kWh. Sin embargo, muchas etiquetas técnicas en secadoras, microondas, bombas de agua o herramientas solo indican Voltaje (V) y Amperaje (A). Multiplicar Voltios por Amperios da la potencia aparente (VA), que sobrestima el consumo real en motores si no aplicas el Factor de Potencia (FP).',
        'Los equipos puramente resistivos como tostadoras, hervidores o radiadores eléctricos tienen un Factor de Potencia cercano a 1,00: casi toda la potencia aparente se convierte en vatios facturados. En cambio, motores inductivos presentes en neveras, lavadoras, ventiladores y compresores suelen trabajar entre 0,75 y 0,90 de FP. Incorporar este parámetro permite que WattRatio refleje fielmente lo que mide tu contador eléctrico.',
        'Otro factor clave es el ciclo de trabajo. Un frigorífico de 180W no consume 180W durante las 24 horas del día: su compresor entra en marcha aproximadamente entre un 30% y un 40% del tiempo, por lo que introducir 8 horas efectivas al día ofrece una estimación realista frente a un cálculo irreal de 24 horas continuas. Para routers Wi-Fi, acuarios o servidores siempre activos, sí corresponde usar 24 horas/día.',
        'La tarifa local cambia completamente el presupuesto: un calefactor de 1.500W usado 5 horas por noche cuesta unos 56 €/mes en España (0,25 €/kWh), alrededor de $473 MXN en tarifa CFE Básica de México, pero se dispara a más de $1.460 MXN/mes si caes en tarifa DAC ($6,50 MXN/kWh), o sobre $202.500 COP/mes en Colombia. Usa los botones de tarifa regional arriba para ver tu impacto exacto.',
      ],
      formulas: [
        {
          label: 'Potencia Real (Vatios)',
          expression: 'W = Voltios × Amperios × Factor de Potencia',
          note: 'Usa FP = 1,0 en resistencias/calefactores, 0,85 en motores, o introduce Vatios directamente.',
        },
        {
          label: 'Energía Diaria (kWh)',
          expression: 'kWh diarios = (Vatios × Horas/Día) ÷ 1.000',
          note: 'El mes se calcula con precisión usando (Días/Semana × 52 ÷ 12) = 4,333 semanas/mes.',
        },
        {
          label: 'Costo Eléctrico',
          expression: 'Costo = kWh × Tarifa Local por kWh',
          note: 'Compara el gasto de tu equipo frente a referencias comunes del hogar en la gráfica.',
        },
      ],
      tipsHeading: 'Consejos Prácticos para Reducir el Gasto de Electrodomésticos',
      tips: [
        'Comprueba aparatos con ciclo intermitente (neveras, deshumidificadores, calefactores) con un vatímetro digital de enchufe durante 24 horas para conocer sus kWh reales.',
        'Programa lavavajillas, secadora y termo eléctrico en horas valle si tienes discriminación horaria en tu contrato.',
        'Limpia los filtros de la secadora y las bobinas traseras del refrigerador cada 6 meses: menos obstrucción significa ciclos más cortos y menor factura.',
      ],
      faqs: [
        {
          q: '¿Cómo convierto Amperios a Vatios si la etiqueta no indica W?',
          a: 'Cambia el modo de entrada a "Voltios × Amperios × FP", introduce el voltaje de tu país (120V en México/Colombia/EE. UU., 230V en España), los amperios de la placa y elige un factor de potencia (1,0 para resistencias o 0,85 para motores).',
        },
        {
          q: '¿Por qué mi refrigerador gasta menos que multiplicar sus vatios por 24 horas?',
          a: 'Porque el compresor se enciende y apaga para mantener la temperatura interna. Una nevera moderna trabaja alrededor de 7 a 9 horas efectivas al día, consumiendo entre 1,0 y 1,8 kWh diarios.',
        },
        {
          q: '¿Qué tarifa por kWh debo usar en España, México o Colombia?',
          a: 'Puedes usar los presets rápidos (España 0,25 €, México Básico $2,10 MXN, México DAC $6,50 MXN, Colombia $900 COP) o escribir la tarifa exacta que aparece en tu último recibo.',
        },
        {
          q: '¿El cálculo incluye impuestos y cargos fijos de potencia?',
          a: 'Calcula el costo variable de energía consumida. Para incluir impuestos y peajes, divide el importe total de tu factura entre el total de kWh consumidos e introduce esa tarifa efectiva.',
        },
      ],
    },
    ac: {
      key: 'ac',
      icon: 'wind',
      imageStem: 'tool-ac-inverter',
      imageAlt: 'Aire acondicionado split Inverter enfriando una habitación eficiente',
      impactBadge: 'Ahorra hasta 38%',
      category: 'Climatización',
      shortTitle: 'Consumo Aire Acondicionado',
      title: 'Calculadora de Consumo de Aire Acondicionado',
      metaTitle: 'Calculadora de Consumo de Aire Acondicionado (BTU, Inverter vs Estándar) | WattRatio',
      metaDescription:
        'Calcula cuánto gasta tu aire acondicionado por noche (8h), al mes y en un verano de 4 meses. Compara Inverter vs Estándar y el ahorro real de subir +2 °C en modo Eco.',
      heroSummary:
        'Simula ciclos reales de compresor según capacidad en BTU (5.000–24.000 BTU), tecnología Inverter vs Estándar y temperatura para conocer tu costo nocturno, mensual y de verano.',
      cardBenefit: 'Presets BTU, ahorro Inverter vs Estándar y efecto +2 °C modo Eco.',
      guideHeading: 'Por Qué los Vatios Nominales Engañan al Calcular tu Aire Acondicionado',
      guideParagraphs: [
        'El aire acondicionado suele ser el mayor responsable de las subidas de factura en verano, pero multiplicar sus vatios máximos por las horas de uso produce cifras infladas. En la práctica, un equipo de climatización no trabaja al 100% de forma ininterrumpida: una vez alcanzada la temperatura deseada, el compresor de un modelo estándar se apaga y vuelve a arrancar en ciclos que promedian entre el 65% y el 85% de la potencia máxima.',
        'La tecnología Inverter transforma radicalmente ese consumo. En lugar de detenerse y arrancar a máxima potencia una y otra vez, un compresor inverter modula su velocidad entre el 25% y el 50% para sostener la temperatura con suavidad. Al eliminar picos de arranque y operar en su zona de mayor rendimiento térmico, un split Inverter ahorra entre un 30% y un 35% de electricidad frente a un equipo tradicional de los mismos BTU.',
        'La temperatura del mando tiene un impacto enorme: subir apenas 1 °C reduce el gasto energético alrededor de un 6% a 8%. Pasar de un ajuste muy frío de 20 °C a un nivel equilibrado o Eco de 24 °C–25 °C —especialmente acompañado de un ventilador de techo de solo 30W— puede recortar entre un 12% y un 25% tu factura de los 4 meses de verano sin perder confort al dormir.',
        'Elige la capacidad en BTU de tu equipo (desde 5.000 BTU para dormitorios hasta 24.000 BTU para salones amplios) o introduce vatios personalizados. WattRatio desglosa tu costo por noche de 8 horas, el total mensual, la temporada de 4 meses de verano y el ahorro exacto de cambiar a Inverter o subir +2 °C.',
      ],
      formulas: [
        {
          label: 'Consumo Medio Efectivo',
          expression: 'W Medios = W Nominales × Factor Compresor × Factor Temp.',
          note: 'Estándar aplica ciclo ~0,78; Inverter promedia ~0,52 tras enfriar la habitación.',
        },
        {
          label: 'Costo por Noche (8 horas)',
          expression: 'Costo Noche = (W Medios × 8 ÷ 1.000) × Tarifa',
          note: 'Ideal para presupuestar el uso nocturno durante olas de calor.',
        },
        {
          label: 'Temporada de Verano (4 Meses)',
          expression: 'Costo Verano = Costo Mensual × 4',
          note: 'Incluye comparativa anual Inverter vs Estándar y ahorro del modo Eco (+2 °C ≈ 14%).',
        },
      ],
      tipsHeading: 'Estrategias Reales para Bajar la Factura del Aire Acondicionado',
      tips: [
        'Combina el aire a 25 °C con un ventilador de techo DC (~25–35W): la brisa genera una sensación térmica 2 °C–3 °C más fresca por céntimos al día.',
        'Lava los filtros del split cada 30 días en temporada alta: la suciedad restringe el caudal de aire y obliga al compresor a trabajar más tiempo.',
        'Baja persianas o cierra cortinas térmicas en ventanas orientadas al sur y oeste antes del mediodía para frenar la entrada de calor solar.',
      ],
      faqs: [
        {
          q: '¿Cuántos vatios consume un aire acondicionado de 12.000 BTU (1 tonelada)?',
          a: 'Un equipo estándar de 12.000 BTU suele consumir entre 1.050W y 1.200W a plena carga, mientras que un modelo Inverter eficiente promedia entre 550W y 750W una vez estabilizada la estancia.',
        },
        {
          q: '¿Cuánto cuesta dejar el aire acondicionado encendido toda la noche (8 horas)?',
          a: 'Con una tarifa de 0,25 €/kWh en España, un Inverter de 12.000 BTU en modo Equilibrado cuesta alrededor de 1,15 € a 1,45 € por noche; en México DAC ($6,50 MXN) ronda $30–$38 MXN por noche.',
        },
        {
          q: '¿Merece la pena pagar más por un aire acondicionado Inverter?',
          a: 'Si utilizas climatización 6 o más horas al día durante varios meses al año —especialmente en España, California o México DAC— el ahorro eléctrico suele amortizar la diferencia de precio en 1 o 2 veranos.',
        },
        {
          q: '¿Gasta menos dejar el aire encendido todo el día o apagarlo al salir?',
          a: 'Apagarlo al salir siempre ahorra más energía. Mantener la casa fría cuando está vacía implica compensar continuamente la entrada de calor exterior durante horas.',
        },
      ],
    },
    powerStation: {
      key: 'powerStation',
      icon: 'battery',
      imageStem: 'tool-power-station',
      imageAlt: 'Estación de energía portátil LiFePO4 alimentando equipos durante un apagón',
      impactBadge: 'Pérdida Real Inversor',
      category: 'Respaldo Portátil',
      shortTitle: 'Autonomía Estación Portátil',
      title: 'Calculadora de Autonomía de Estación de Energía Portátil',
      metaTitle: 'Calculadora de Autonomía Estación de Energía Portátil (Pérdida Real Inversor) | WattRatio',
      metaDescription:
        'Calcula las horas reales de una estación de energía portátil con pérdida del inversor AC (85%), autoconsumo (15-25W), LiFePO4 vs NMC, ciclos de carga y recarga solar de 200W.',
      heroSummary:
        'Calcula autonomía realista para apagones y camping contemplando eficiencia real AC (85%) vs DC/USB (94%), autoconsumo del inversor (15–25W), ciclos de trabajo y recarga solar.',
      cardBenefit: 'Eficiencia AC vs DC real, autoconsumo, múltiples cargas y recarga solar.',
      guideHeading: 'Por Qué Tu Estación de Energía Dura Menos que "Wh ÷ Vatios"',
      guideParagraphs: [
        'Si divides una estación portátil de 1.024 Wh entre una carga de 100W, la aritmética simple promete 10,24 horas. Sin embargo, en pruebas reales de apagón la batería se apaga alrededor de las 7,5 horas. Tres pérdidas físicas inevitables explican la diferencia: profundidad útil de descarga (DoD), eficiencia de conversión del inversor AC y consumo en vacío del propio inversor.',
        'Primero, el sistema de gestión BMS protege las celdas reservando un margen de seguridad: las baterías LiFePO4 entregan cerca del 90% útil frente al ~85% de las baterías NMC tradicionales. Segundo, convertir corriente continua (DC) a alterna de 120V/230V (AC) disipa alrededor del 15% en calor (85% de eficiencia). Tercero, el simple hecho de encender el botón AC consume entre 15W y 25W de forma continua aunque solo conectes un router de 10W.',
        'Por eso alimentar equipos ligeros (routers, portátiles, luces LED o equipos CPAP con adaptador de 12V) directamente por USB-C o salida DC 12V marca una diferencia enorme: la regulación DC-DC trabaja al 94% sin apenas consumo en vacío, alargando entre un 25% y un 45% la duración real con la misma batería.',
        'WattRatio también contempla cargas intermitentes como una nevera (por ejemplo, 150W con ciclo del 35% promedia ~52,5W continuos, pero exige un pico de arranque 3×–5×). Nuestro constructor multi-dispositivo advierte riesgos de pico, compara la promesa de marketing con la autonomía real, recomienda la capacidad ideal y estima el tiempo de recarga por enchufe vs panel solar de 200W.',
      ],
      formulas: [
        {
          label: 'Energía Útil Real (Wh)',
          expression: 'Wh Útiles = Capacidad Wh × DoD Química × Eficiencia Salida',
          note: 'LiFePO4 usa 0,90 DoD (NMC 0,85); salida AC usa 0,85 y DC/USB usa 0,94.',
        },
        {
          label: 'Autonomía Real (Horas)',
          expression: 'Horas = Wh Útiles ÷ (Carga Efectiva W + Autoconsumo Inversor W)',
          note: 'El modo AC añade 15W–25W de consumo interno; DC/USB añade solo ~2W.',
        },
        {
          label: 'Tiempo de Recarga Solar (Panel 200W)',
          expression: 'Horas de Sol = Capacidad Wh ÷ (200W × 0,75 Rendimiento Real)',
          note: 'Un panel portátil de 200W suele entregar ~150W medios reales a pleno sol.',
        },
      ],
      tipsHeading: 'Cómo Exprimir Más Horas de tu Estación Portátil en un Apagón',
      tips: [
        'Apaga completamente el botón de salida AC cuando solo cargues móviles o portátiles por USB-C; evitarás perder 360–600 Wh cada 24 horas en autoconsumo.',
        'Mantén cerradas las puertas del refrigerador durante el corte eléctrico para reducir el ciclo del compresor.',
        'Revisa tanto la potencia continua como el pico de arranque antes de enchufar neveras, microondas o cafeteras.',
      ],
      faqs: [
        {
          q: '¿Cuántas horas aguanta una estación de 1.000 Wh con una nevera doméstica?',
          a: 'Una nevera moderna de 150W con ciclo del 35% promedia ~53W más ~20W de autoconsumo del inversor AC (~73W totales). En una estación LiFePO4 de 1.024 Wh (~783 Wh útiles AC) obtendrás entre 10 y 11 horas reales.',
        },
        {
          q: '¿Conviene más LiFePO4 o NMC para respaldo en casa?',
          a: 'LiFePO4 es claramente superior para respaldo doméstico y uso frecuente: supera los 3.000 ciclos de carga, ofrece mayor seguridad térmica y mejor capacidad útil que los 500–800 ciclos del litio NMC.',
        },
        {
          q: '¿Por qué el modo AC agota rápido la batería con un router pequeño?',
          a: 'Un router de 12W más 20W de autoconsumo del inversor suma 32W: más de la mitad de la energía se pierde manteniendo activo el inversor. Usar un cable directo de 12V DC reduce el consumo a ~14W y duplica la autonomía.',
        },
        {
          q: '¿Cuánto tarda un panel solar portátil de 200W en cargar 1.000 Wh?',
          a: 'Con sol despejado, un panel de 200W entrega unos 140W–160W reales, necesitando entre 6,5 y 7,5 horas de sol pico (aproximadamente día y medio soleado) para cargar del 0% al 100%.',
        },
      ],
    },
    solarBattery: {
      key: 'solarBattery',
      icon: 'sun',
      imageStem: 'tool-solar-battery',
      imageAlt: 'Paneles solares monocristalinos con banco de baterías LiFePO4 y controlador MPPT',
      impactBadge: 'Dimensionado LiFePO4',
      category: 'Solar Off-Grid',
      shortTitle: 'Paneles Solares y Baterías',
      title: 'Calculadora de Paneles Solares y Batería de Respaldo',
      metaTitle: 'Calculadora de Paneles Solares y Baterías Off-Grid (Wh, Ah y MPPT) | WattRatio',
      metaDescription:
        'Dimensiona tus paneles solares, banco de baterías LiFePO4 o AGM (Wh y Ah), controlador MPPT mínimo en amperios e inversor de onda pura para sistemas de 12V, 24V o 48V.',
      heroSummary:
        'Dimensiona un sistema solar aislado o de respaldo en 12V, 24V o 48V: potencia solar y número de paneles, banco de baterías LiFePO4 vs AGM en Wh y Ah, regulador MPPT e inversor de onda pura.',
      cardBenefit: 'Paneles solares W, baterías LiFePO4/AGM en Ah, MPPT e inversor.',
      guideHeading: 'Cómo Dimensionar un Sistema Solar con Baterías Sin Quedarte Corto',
      guideParagraphs: [
        'Diseñar una instalación solar aislada para una casa de campo, furgoneta camper o respaldo doméstico empieza siempre por tu Consumo Diario en Vatios-hora (Wh), nunca comprando paneles al azar. Todo sistema solar equilibrado depende de tres pilares: captación diaria (paneles + Horas Solares Pico), almacenamiento para días nublados (capacidad de batería y profundidad de descarga útil) y electrónica de potencia (regulador MPPT e inversor de onda pura).',
        'Los paneles solares nunca producen su potencia de laboratorio durante todo el día. Las pérdidas por temperatura en el techo, caída en cableado, polvo y eficiencia de conversión obligan a dividir tu consumo diario entre ~0,78 (eficiencia global del sistema) antes de dividir por las Horas Solares Pico (HSP) de tu ubicación. Recuerda que las HSP equivalen a horas de irradiación estándar de 1.000 W/m²: unas 3,0–3,5 h en inviernos nublados, 4,5 h de media y 5,5–6,0 h en zonas muy soleadas de España o México.',
        'Elegir LiFePO4 frente a plomo-ácido AGM transforma el tamaño y presupuesto de las baterías. Las baterías AGM no deben descargarse más allá del 50% (DoD 0,50) si quieres evitar degradación prematura, obligándote a duplicar la capacidad comprada. Las baterías LiFePO4 de ciclo profundo aprovechan el 80% útil (DoD 0,80) durante más de 3.000 ciclos y pesan menos de la mitad.',
        'El voltaje del banco (12V, 24V o 48V) determina la corriente que circulará por tus cables y por el controlador MPPT. Como Amperios = Vatios ÷ Voltios, subir de 12V a 24V reduce el amperaje a la mitad, permitiendo cableado más fino y controladores MPPT más económicos en arreglos superiores a 1.000W.',
      ],
      formulas: [
        {
          label: 'Potencia Solar Requerida (W)',
          expression: 'Solar W = (Wh Diarios ÷ 0,78 Eficiencia) ÷ Horas Solares Pico',
          note: 'Contempla pérdidas térmicas de paneles, cableado, MPPT e ida y vuelta de batería.',
        },
        {
          label: 'Banco de Baterías Mínimo (Wh y Ah)',
          expression: 'Banco Wh = (Wh Diarios × Días Autonomía) ÷ (DoD × 0,88 Ef. Inversor)',
          note: 'DoD = 0,80 en LiFePO4 y 0,50 en AGM. Divide Wh entre 12V, 24V o 48V para obtener Ah.',
        },
        {
          label: 'Regulador MPPT Mínimo (Amperios)',
          expression: 'Amperios MPPT = (Potencia Solar W ÷ Voltaje Sistema) × 1,25 Margen',
          note: 'El margen de seguridad 1,25× protege frente a picos de irradiación en días fríos.',
        },
      ],
      tipsHeading: 'Claves de Ingeniería Antes de Comprar Componentes Solares',
      tips: [
        'Usa 12V para consumos pequeños (<1.000W), 24V entre 1.000W y 3.000W, y 48V para respaldo residencial por encima de 3.000W.',
        'Si dependes del sistema todo el año, introduce las Horas Solares Pico del mes de invierno más desfavorable.',
        'Instala siempre fusibles DC adecuados (como clase T en litio) junto al borne positivo de la batería y cable de cobre bien dimensionado.',
      ],
      faqs: [
        {
          q: '¿Cuántos paneles solares necesito para 3.000 Wh (3 kWh) al día?',
          a: 'Con 4,5 Horas Solares Pico y 0,78 de eficiencia global necesitas unos 855W solares, que se cubren cómodamente con tres paneles de 300W o dos a tres paneles monocristalinos de 400W.',
        },
        {
          q: '¿Por qué un banco AGM sale mucho más grande que uno LiFePO4?',
          a: 'Porque las baterías AGM se limitan al 50% de descarga útil para no sulfatarse rápido, mientras que LiFePO4 ofrece un 80% útil seguro. Así necesitas un 37,5% menos de Ah nominales en litio.',
        },
        {
          q: '¿Qué regulador MPPT necesito para 1.200W de paneles en batería de 24V?',
          a: '1.200W ÷ 24V = 50A nominales. Con un margen de seguridad del 25% (62,5A), conviene un controlador MPPT de 60A–80A o pasar a banco de 48V con un MPPT de 40A.',
        },
        {
          q: '¿Puedo ahorrar dinero usando un inversor de onda modificada?',
          a: 'No es recomendable. Los inversores de onda modificada causan zumbidos, sobrecalentamiento o fallos en neveras, microondas, herramientas con motor y fuentes de alimentación modernas con Active PFC.',
        },
      ],
    },
    gamingPc: {
      key: 'gamingPc',
      icon: 'cpu',
      imageStem: 'tool-gaming-pc',
      imageAlt: 'PC gamer y estación de trabajo con doble monitor y respaldo SAI de onda pura',
      impactBadge: 'Consumo 80+ y SAI',
      category: 'PC y Oficina',
      shortTitle: 'Consumo PC Gamer y Oficina',
      title: 'Calculadora de Consumo de PC Gamer y Oficina',
      metaTitle: 'Calculadora de Consumo de PC Gamer y Oficina (+ SAI / UPS Recomendado) | WattRatio',
      metaDescription:
        'Calcula cuánto gasta tu PC gamer o de trabajo con eficiencia de fuente 80+ Bronze/Gold/Platinum, varios monitores, ahorro de Suspensión vs 24/7 y tamaño de SAI / UPS onda pura.',
      heroSummary:
        'Calcula el consumo real en enchufe según gama de PC, certificación 80+ de tu fuente, número de monitores, horas de juego y trabajo, ahorro frente a 24/7 y SAI / UPS de onda pura recomendado.',
      cardBenefit: 'Gamas de PC, eficiencia 80+, monitores, ahorro Suspensión y SAI/UPS.',
      guideHeading: 'Consumo Real en Enchufe, Eficiencia 80+ y Protección SAI / UPS para Tu PC',
      guideParagraphs: [
        'Un error muy extendido es calcular el gasto eléctrico mirando la potencia máxima de la fuente de alimentación: tener una fuente de 850W no significa que tu PC consuma 850W todo el día. Un ordenador gamer de gama media suele demandar entre 300W y 380W DC jugando a 1440p/4K y baja a 55W–85W al navegar, estudiar o programar. Solo equipos tope de gama con tarjetas RTX 4090/5090 superan los 550W–650W bajo carga máxima.',
        'Sin embargo, lo que cobra tu compañía eléctrica es el consumo en pared (AC), que siempre es mayor al consumo interno (DC) por la pérdida de conversión de la fuente. A carga media, una fuente 80 Plus Bronze ronda el 85% de eficiencia (15% perdido en calor), una 80 Plus Gold alcanza el 90% y una Platinum llega al 92%. Por ejemplo, 450W internos en una fuente Bronze al 85% exigen 529W reales del enchufe.',
        'Los monitores multiplican silenciosamente el consumo en escritorios de trabajo y gaming. Cada monitor de 27"–32" IPS u OLED consume unos 30W a 45W encendido. Tres pantallas activas 10 horas diarias añaden más de 105W continuos, igualando o superando el consumo de un portátil de oficina.',
        'Dejar el ordenador encendido las 24 horas en lugar de suspenderlo (~5W) desperdicia cientos de kWh cada año en consumo inútil y desgaste de ventiladores. Además, como las fuentes modernas con Active PFC pueden apagarse bruscamente con SAI baratos de onda simulada, WattRatio calcula exactamente los Vatios y VA recomendados para un SAI / UPS de onda sinusoidal pura.',
      ],
      formulas: [
        {
          label: 'Consumo Real en Pared (W)',
          expression: 'W Pared = (W Componentes DC ÷ Eficiencia Fuente) + (Monitores × 35W)',
          note: 'Eficiencia típica: 80+ Bronze ≈ 0,85, Gold ≈ 0,90, Platinum ≈ 0,92.',
        },
        {
          label: 'Energía Diaria (kWh)',
          expression: 'kWh/día = [(W Juego × Hrs Juego) + (W Trabajo × Hrs Trabajo) + (5W Suspensión × Resto)] ÷ 1.000',
          note: 'Compara tu horario real frente a dejar el equipo encendido 24/7 sin suspender.',
        },
        {
          label: 'SAI / UPS Onda Pura Recomendado',
          expression: 'UPS W ≥ W Pico Pared × 1,25  |  UPS VA ≥ UPS W ÷ 0,65',
          note: 'Un 25% de margen garantiza conmutación segura durante partidas con carga gráfica alta.',
        },
      ],
      tipsHeading: 'Cómo Reducir el Consumo de tu PC Gamer Sin Perder Rendimiento',
      tips: [
        'Configura la suspensión automática tras 15 minutos de inactividad y el apagado de pantalla a los 5–10 minutos.',
        'Aplica un ligero undervolt a la GPU o limita los FPS a los Hz de tu monitor (ej. 144 FPS) para reducir hasta un 25%–30% el consumo gráfico.',
        'Protege fuentes Active PFC con un SAI de onda sinusoidal pura dimensionado al menos un 25% por encima de tu pico real en pared.',
      ],
      faqs: [
        {
          q: '¿Cuánto cuesta tener un PC gamer al mes en la factura de luz?',
          a: 'Un PC gamer de gama media (350W jugando, 70W trabajando) con 2 monitores usado 3 horas de juego y 4 de trabajo al día consume unos 55–65 kWh/mes: unos 14–16 €/mes en España o $125–$140 MXN en tarifa básica ($400 MXN en DAC).',
        },
        {
          q: '¿Compensa cambiar de una fuente 80+ Bronze a Gold o Platinum?',
          a: 'Si usas el PC 6 o más horas al día en países con tarifa elevada (España, California o México DAC), pasar a Gold o Platinum recorta un 5%–8% del consumo total del ordenador con menos ruido y calor.',
        },
        {
          q: '¿Cuánto dinero ahorro usando Suspensión en vez de dejar el PC encendido 24/7?',
          a: 'Un PC de escritorio encendido sin hacer nada con monitores desperdicia entre 1,5 y 2,2 kWh diarios, lo que puede suponer más de 120 €–200 € al año tirados a la basura.',
        },
        {
          q: '¿De cuántos VA debe ser el SAI / UPS para un PC gamer potente?',
          a: 'Un equipo de gama alta con pico de ~650W en pared más un monitor (~685W) requiere un SAI capaz de entregar al menos 850W–900W reales, es decir, un modelo de 1350VA–1500VA de onda sinusoidal pura.',
        },
      ],
    },
    vampirePower: {
      key: 'vampirePower',
      icon: 'plug',
      imageStem: 'tool-vampire-power',
      imageAlt: 'Regleta inteligente eliminando el consumo fantasma 24/7 en equipos electrónicos',
      impactBadge: 'Corta Vampiros 24/7',
      category: 'Consumo Fantasma',
      shortTitle: 'Consumo Fantasma (Standby)',
      title: 'Calculadora de Consumo Fantasma de Electricidad',
      metaTitle: 'Calculadora de Consumo Fantasma (Standby) y Retorno de Regleta Inteligente | WattRatio',
      metaDescription:
        'Audita el consumo fantasma 24/7 de decodificadores, consolas, TV, barras de sonido, cafeteras y cargadores. Descubre tus 3 mayores culpables y los meses de amortización de una regleta inteligente.',
      heroSummary:
        'Audita tus cargas silenciosas 24/7 con contadores interactivos, identifica los 3 mayores vampiros eléctricos (desmontando el mito del cargador de 0,2W) y calcula el retorno de una regleta inteligente.',
      cardBenefit: 'Auditoría interactiva, Top 3 culpables y meses de retorno de regleta.',
      guideHeading: 'Consumo Fantasma al Descubierto: Qué Aparatos Disparan tu Recibo y Cuáles Son un Mito',
      guideParagraphs: [
        'El consumo fantasma —o consumo en standby— es la energía silenciosa que absorben los aparatos electrónicos las 24 horas del día, los 365 días del año (8.760 horas anuales) aunque parezcan apagados. Como el contador corre sin descanso, un decodificador de televisión por cable de apenas 18W desperdicia 157,7 kWh al año. Una regla rápida muy útil: cada 10 Vatios de consumo continuo 24/7 equivalen a 87,6 kWh anuales (casi 22 €/año en España o $570 MXN/año en México DAC).',
        'No todos los enchufes merecen la misma preocupación. Muchos artículos antiguos siguen insistiendo en desenchufar los cargadores del móvil cada mañana, pero los cargadores USB certificados modernos consumen apenas 0,1W a 0,2W en vacío: desenchufar cuatro cargadores ahorra poco más de 1 € al año completo. El ahorro real está en atacar los verdaderos devoradores ocultos.',
        'Los auténticos culpables en casa son los decodificadores de TV/cable antiguos (15W–28W constantes), cafeteras automáticas o de goteo en espera caliente (18W–30W), consolas de videojuegos en modo Inicio Rápido o Reposo (10W–18W frente a 0,5W en modo Ahorro), ordenadores en suspensión híbrida (8W–15W), barras de sonido con subwoofer inalámbrico (6W–12W) e impresoras en espera Wi-Fi (5W–10W).',
        'Ajusta las cantidades en la auditoría interactiva superior para reflejar tu hogar. WattRatio suma tus vatios fantasma totales, destaca tu Top 3 de mayores culpables anuales y calcula en cuántos meses se amortiza una regleta inteligente o maestro-esclavo aplicada a los dispositivos controlables (dejando fuera el router Wi-Fi para que el cálculo sea 100% realista).',
      ],
      formulas: [
        {
          label: 'Energía Fantasma Anual (kWh)',
          expression: 'kWh Anuales = (Vatios Standby Totales × 8.760 h) ÷ 1.000',
          note: 'Cada 1 W conectado 24/7 suma exactamente 8,76 kWh al año.',
        },
        {
          label: 'Ahorro Controlable con Regleta',
          expression: 'Ahorro Anual = (Vatios Controlables × 8,76) × Tarifa',
          note: 'Excluye el router Wi-Fi que suele permanecer encendido todo el día.',
        },
        {
          label: 'Retorno de Regleta Inteligente (ROI)',
          expression: 'Meses de Retorno = Costo Regleta ÷ (Ahorro Controlable Anual ÷ 12)',
          note: 'En hogares con decodificador, consola y escritorio suele amortizarse en 5 a 12 meses.',
        },
      ],
      tipsHeading: 'Soluciones de 5 Minutos para Eliminar el Consumo Fantasma',
      tips: [
        'Cambia tu PlayStation o Xbox de "Modo Reposo / Inicio Rápido" a "Ahorro de Energía / Apagado completo" en ajustes: ahorras más de 100 kWh al año gratis.',
        'Conecta tele, barra de sonido, subwoofer y decodificador a una regleta maestro-esclavo para cortar todo el conjunto al apagar la TV.',
        'No pierdas tiempo desconectando cargadores modernos de 0,2W: concéntrate en el Top 3 de culpables que señala tu auditoría.',
      ],
      faqs: [
        {
          q: '¿Cuánto representa el consumo fantasma en una factura doméstica media?',
          a: 'Estudios energéticos internacionales estiman que el standby supone entre el 5% y el 10% de la electricidad residencial, fácilmente entre 80 € y 200 € al año según el equipamiento y la tarifa local.',
        },
        {
          q: '¿Es verdad que dejar el cargador del móvil enchufado gasta mucha luz?',
          a: 'No, hoy es un mito heredado de transformadores antiguos. Un cargador USB moderno en vacío consume alrededor de 0,1W–0,2W, lo que cuesta menos de 0,45 € al año completo.',
        },
        {
          q: '¿Conviene apagar el router Wi-Fi todas las noches?',
          a: 'Un router de 9W consume unos 79 kWh al año (~20 € en España). Apagarlo 8 horas por noche solo ahorra un tercio y desconecta cámaras, alarmas o actualizaciones nocturnas, por lo que no se incluye en el ahorro de regleta.',
        },
        {
          q: '¿En cuánto tiempo se amortiza una regleta inteligente o con interruptores?',
          a: 'Si eliminas 35W a 50W de standby controlable (consola, barra de sonido, cafetera, periféricos de PC), ahorrarás entre 300 y 438 kWh al año, recuperando el precio de la regleta en unos 4 a 10 meses.',
        },
      ],
    },
  },
};
