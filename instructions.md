
The /Users/A19893678/Documents/Home/Hokej/data/TempProSensor_Export_TP350S_12032026.csv file contains temperature and humidity data with 15min intervals. 
I'd need a python script, which analyzes the time series, considering the following parameters:
Parametre a kritériá hodnotenia tepelno-vlhkostnej mikroklímy športových šatní
Na objektívne posúdenie mikroklimatických podmienok v hokejových šatniach odporúčam vyhodnotiť nasledujúce parametre na základe kontinuálneho monitorovania teploty a relatívnej vlhkosti vzduchu.
Hodnotený parameter	Hodnotiace kritérium	Jednotka
Minimálna teplota	Najnižšia zaznamenaná teplota	°C
Maximálna teplota	Najvyššia zaznamenaná teplota	°C
Priemerná teplota	Časovo vážený priemer teploty	°C
Minimálna relatívna vlhkosť	Najnižšia zaznamenaná relatívna vlhkosť	%
Maximálna relatívna vlhkosť	Najvyššia zaznamenaná relatívna vlhkosť	%
Priemerná relatívna vlhkosť	Časovo vážený priemer relatívnej vlhkosti	%
Čas s vyhovujúcou teplotou	T ≥ 20 °C	h
Čas s nevyhovujúcou teplotou	T < 20 °C	h
Čas s vyhovujúcou vlhkosťou	RH = 30–70 %	h
Čas s príliš nízkou vlhkosťou	RH < 30 %	h
Čas s nadlimitnou vlhkosťou	RH > 70 %	h
Čas s výrazne zvýšenou vlhkosťou	RH > 80 %	h
Čas s extrémne vysokou vlhkosťou	RH > 90 %	h
Najdlhšie súvislé obdobie nevyhovujúcej teploty	Trvanie neprerušeného poklesu pod 20 °C	h
Najdlhšie súvislé obdobie nadlimitnej vlhkosti	Trvanie neprerušeného prekročenia 70 % RH	h
Počet teplotných odchýlok	Frekvencia poklesov pod stanovený limit	počet
Počet vlhkostných odchýlok	Frekvencia prekročení stanovených limitov	počet
Teplota rosného bodu	Posúdenie rizika kondenzácie vodnej pary	°C
Čas obnovy vyhovujúcich podmienok	Čas potrebný na návrat do vyhovujúceho rozsahu po tréningu	min, h

Percentuálne vyhodnotenie súladu s predpísanými podmienkami
Hodnotený parameter	Hodnotiace kritérium	Jednotka
Podiel času s vyhovujúcou teplotou	T ≥ 20 °C	% času
Podiel času s nevyhovujúcou teplotou	T < 20 °C	% času
Podiel času s vyhovujúcou relatívnou vlhkosťou	30 % ≤ RH ≤ 70 %	% času
Podiel času s nevyhovujúcou relatívnou vlhkosťou	RH < 30 % alebo RH > 70 %	% času
Podiel času s príliš nízkou vlhkosťou	RH < 30 %	% času
Podiel času s nadlimitnou vlhkosťou	RH > 70 %	% času
Podiel času s výrazne zvýšenou vlhkosťou	RH > 80 %	% času
Podiel času s extrémne vysokou vlhkosťou	RH > 90 %	% času
Podiel času s celkovo vyhovujúcou mikroklímou	Súčasne T ≥ 20 °C a RH = 30–70 %	% času
Podiel času s celkovo nevyhovujúcou mikroklímou	Aspoň jeden z parametrov mimo predpísaného rozsahu	% času
Podiel času so súčasne nevyhovujúcou teplotou aj vlhkosťou	Oba parametre súčasne mimo predpísaného rozsahu	% času

The script should provide a html output with relevant visualizations. Výstup prosím vypracuj v slovenčine
