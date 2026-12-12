# hr_recipes.py: receptury renderu hi-res (3x) dla wszystkich atlasów postaci: zestaw -> (animacja Mixamo, fazy); atlas -> (rig, zestawy, zmienne środowiska)
def b(nf, k): return sorted({round(i * (nf - 1) / (k - 1)) for i in range(k)})
RIFLE = {'walk': ('rifle_walk', list(range(0, 40, 4))), 'idle': ('rifle_idle', [0]), 'run': ('rifle_run', b(23, 8)), 'sneak': ('rifle_crouch_walk', [i * 60 // 8 for i in range(8)]),
         'fire': ('rifle_fire', b(9, 4)), 'reload': ('reload', b(111, 8)), 'death': ('rifle_death', b(115, 8))}
X = {'pcrawl': ('prone_crawl', [i * 71 // 8 for i in range(8)]), 'pidle': ('prone_idle', [0]), 'pfire': ('prone_fire', b(14, 4)), 'caim': ('crouch_aim', [0]),
     'climb': ('climb_ladder', [i * 24 // 8 for i in range(8)]), 'dback': ('death_back', b(139, 8))}
G = {'gidle': ('pistol_idle', [0]), 'gwalk': ('pistol_walk', [0, 3, 6, 9, 12, 15, 18, 21]), 'grun': ('pistol_run', [0, 3, 6, 9, 12, 15, 18, 21]), 'gfire': ('pistol_fire', [0, 3, 6, 9, 13])}
U3 = {'uwalk': ('walking', list(range(0, 32, 4))), 'urun': ('running', [0, 3, 6, 9, 12, 14, 16, 18]), 'uidle': ('idle_unarmed', [0, 37, 75, 112, 150, 187, 224, 262])}
UF = dict(U3, pcrawl=('prone_forward', [0, 9, 18, 27, 35, 44, 53, 62]), punch=('punch_combo', list(range(0, 67, 6))), kick=('mma_roundhouse', list(range(0, 51, 5))))
UR = dict(UF, dodge=('dodge_retreat', list(range(0, 68, 9))), jump=('dodge_back_jump', list(range(0, 81, 8))))
SK = {'walk': ('walking', list(range(0, 32, 4))), 'attack': ('punch_combo', list(range(0, 67, 6))), 'death': ('death_back', [0, 20, 39, 59, 79, 99, 118, 138]), 'sidle': ('idle_unarmed', [0, 37, 75, 112, 150, 187, 224, 262])}
RR = dict(UR, walk=RIFLE['walk'], run=RIFLE['run'], idle=RIFLE['idle'])
BASE, KUR, PEL, PLA = 'mag/gracz2/gracz2_rig.glb', 'mag/ekwipunek/stroj_kurtka_rig.glb', 'mag/ekwipunek/stroj_peleryna_rig.glb', 'mag/ekwipunek/stroj_plaszcz_rig.glb'
JOBS = {}
def job(fn, rig, sets, **env): JOBS[fn] = {'rig': rig, 'sets': sets, 'env': env}
job('mx', BASE, RIFLE)
for sfx, rig in (('k', KUR), ('p', PEL), ('c', PLA)): job('mx_' + sfx, rig, RIFLE)
job('mx_g', BASE, G, PISTOL='1')
for sfx, rig in (('k', KUR), ('p', PEL), ('c', PLA)): job('mx_g' + sfx, rig, G, PISTOL='1')
job('mx_x', BASE, X)
for sfx, rig in (('k', KUR), ('p', PEL), ('c', PLA)): job('mx_x' + sfx, rig, X)
job('mx_u', BASE, U3)
for sfx, rig in (('k', KUR), ('p', PEL), ('c', PLA)): job('mx_u' + sfx, rig, U3)
job('mx_r', 'mag/cyborg/cyborg_rig.glb', RR)
job('mx_kr', 'mag/zlomiarze/model/kreska_rig.glb', UF)
job('mx_za', 'mag/zlomiarze/model/zawias_rig.glb', UF)
job('mx_s', 'mag/ekwipunek/szkielet_rig2.glb', SK)
ORDER = ['mx_k', 'mx_p', 'mx_c', 'mx_g', 'mx_gk', 'mx_gp', 'mx_gc', 'mx_x', 'mx_xk', 'mx_xp', 'mx_xc', 'mx_u', 'mx_uk', 'mx_up', 'mx_uc', 'mx_r', 'mx_kr', 'mx_za', 'mx_s']
