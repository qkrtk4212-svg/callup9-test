# JS 함수·전역 심볼 인덱스 — v146

`src/*.js`와 `api.js`는 ES module이 아닌 클래식 스크립트입니다. 이 문서는 현재 소스에서
자동 생성되며, 함수와 최상위 전역 심볼의 파일·줄 위치를 빠르게 찾기 위한 보조 인덱스입니다.

- 이름 있는 함수/화살표 함수 위치 **1356건**
- 대상 파일 **25개**
- 재생성: `python3 tools/generate_js_index.py`

## 파일별 함수 위치 수

| 파일 | 수 |
|---|---:|
| `00-layout-width.js` | 5 |
| `00-preload.js` | 40 |
| `01-data.js` | 65 |
| `01-portraits.js` | 3 |
| `01-rank.js` | 28 |
| `02-state.js` | 119 |
| `03-ui.js` | 329 |
| `04-engine.js` | 159 |
| `05-playback.js` | 18 |
| `06-character-pack.js` | 0 |
| `06-maps-reg.js` | 0 |
| `06-maps.js` | 35 |
| `06-render.js` | 236 |
| `07-main.js` | 29 |
| `08-audio.js` | 19 |
| `09-bgm.js` | 41 |
| `10-gate.js` | 18 |
| `11-devtools.js` | 2 |
| `12-leaderboard.js` | 41 |
| `13-season.js` | 10 |
| `14-mailbox.js` | 8 |
| `15-faceoff.js` | 12 |
| `16-flags.js` | 44 |
| `17-faceoff-fx.js` | 76 |
| `api.js` | 19 |

## 최상위 전역 심볼

### `00-layout-width.js`

| 심볼 | 줄 |
|---|---:|
| — | — |

### `00-preload.js`

| 심볼 | 줄 |
|---|---:|
| `C9Load` | 20 |

### `01-data.js`

| 심볼 | 줄 |
|---|---:|
| `TIERS` | 14 |
| `TIER_RANK` | 15 |
| `TIER_LAUNCH_MAX` | 17 |
| `TIER_RANGE` | 20 |
| `GACHA_PROB` | 27 |
| `STEAL` | 34 |
| `stealAttemptPct` | 47 |
| `stealSuccessPct` | 53 |
| `TRAIN_EXP` | 61 |
| `STAT_COST` | 67 |
| `CALLUP_GAUGE` | 73 |
| `nextTier` | 79 |
| `tierRank` | 81 |
| `TIER_COLOR` | 85 |
| `tierColor` | 96 |
| `TIER_ASSET` | 100 |
| `tierAssetKey` | 104 |
| `tierBadgeStyle` | 106 |
| `tierTextStyle` | 108 |
| `tierRawBg` | 114 |
| `tacticOppoHTML` | 119 |
| `oppPitcherInfoHTML` | 124 |
| `oppBatterInfoHTML` | 134 |
| `matchupLogHTML` | 142 |
| `showMlogTip` | 166 |
| `closeMlogTip` | 187 |
| `TIER_CARD` | 190 |
| `cardBodyStyle` | 204 |
| `tierGlow` | 205 |
| `PITCHERS` | 211 |
| `BATTERS` | 244 |
| `ALL_CARDS` | 299 |
| `TEAMS` | 305 |
| `TEAM_BY_ID` | 564 |
| `teamById` | 565 |
| `teamShort` | 566 |
| `teamEmblem` | 567 |
| `teamEmblemHTML` | 569 |
| `_hexRGB` | 579 |
| `_lum` | 582 |
| `teamTextColor` | 584 |
| `teamEmblemSVG` | 602 |
| `TIER_TABLE` | 624 |
| `tierInfo` | 633 |
| `tierIcon` | 634 |
| `tierBonus` | 635 |
| `applyTierBonus` | 637 |
| `teamName` | 638 |
| `_srgbLin` | 644 |
| `_relLum` | 645 |
| `teamOnColor` | 649 |
| `teamShort` | 659 |
| `teamColor` | 666 |
| `teamCounts` | 672 |
| `activeSets` | 684 |
| `setMods` | 696 |
| `applySetToCard` | 730 |
| `applySetToDeck` | 750 |
| `deckCardList` | 764 |
| `PITCH_POOL` | 773 |
| `PITCH_ARCH` | 779 |
| `MASTERY` | 785 |
| `TIER_ORDER` | 789 |
| `_pick` | 790 |
| `genRepertoire` | 793 |
| `ensureRepertoire` | 816 |
| `PITCH_COURSE` | 819 |
| `pickPitch` | 826 |
| `pitchPlan` | 875 |
| `RESET_HOUR` | 910 |
| `WEEKLY_REWARDS` | 917 |
| `WEEKLY_DAYS` | 926 |
| `weeklyRewardText` | 928 |
| `GACHA_MILESTONE` | 940 |
| `gachaMilestoneRate` | 948 |
| `gachaMilestoneRemain` | 955 |
| `PARK_FACTORS` | 968 |
| `PARK_NEUTRAL` | 977 |
| `parkFactorOf` | 982 |
| `parkIsNeutral` | 983 |
| `parkTone` | 985 |
| `parkRows` | 990 |
| `parkSummary` | 999 |
| `parkBadgeHTML` | 1005 |
| `parkFactor` | 1010 |
| `TITLES` | 1021 |
| `titleById` | 1034 |
| `ownedTitles` | 1035 |
| `AVATARS` | 1040 |
| `avatarById` | 1048 |
| `TICKET_POINT_PRICE` | 1057 |

### `01-portraits.js`

| 심볼 | 줄 |
|---|---:|
| `PORTRAITS` | 5 |
| `portraitSrc` | 87 |
| `UC_PORTRAITS` | 91 |
| `ucRole` | 92 |
| `ucPortraitSrc` | 96 |

### `01-rank.js`

| 심볼 | 줄 |
|---|---:|
| `RANK_TIERS` | 17 |
| `RANK_CHALLENGER` | 25 |
| `RANK_DEMOTE_BUFFER` | 26 |
| `RANK_SEASON_KEEP_PCT` | 27 |
| `RANK_CHAL` | 30 |
| `RANK_OPP_ADJUST_ENABLED` | 42 |
| `RANK_OPP_ADJUST` | 43 |
| `RANK_MATCH` | 50 |
| `RANK_RULES_VERSION` | 51 |
| `RANK_FIRST_REWARD` | 55 |
| `rankInt` | 65 |
| `rankBandIndex` | 68 |
| `rankBand` | 74 |
| `rankTierByPoints` | 76 |
| `rankTierIndex` | 78 |
| `rankEntry` | 84 |
| `rankDemoteLine` | 85 |
| `rankDelta` | 93 |
| `rankApplyDelta` | 101 |
| `rankResolveTier` | 107 |
| `rankSeasonCarry` | 117 |
| `RANK_LEGACY_LO` | 121 |
| `RANK_LEGACY_TO` | 122 |
| `rankMigrateLegacy` | 123 |
| `rankChallengerQuota` | 133 |
| `rankIsActiveAccount` | 139 |
| `rankChallengerEligible` | 143 |
| `rankChallengerSet` | 153 |
| `rankMatchEligible` | 165 |
| `rankMatchSearch` | 178 |
| `rankNow` | 195 |
| `rankState` | 196 |
| `rankSeasonIdNow` | 205 |
| `rankSeasonNo` | 208 |
| `rankMarkPlacement` | 210 |
| `rankInit` | 219 |
| `rankSeasonCheck` | 240 |
| `rankOnGame` | 261 |
| `rankNewlyAchieved` | 270 |
| `rankMyAccount` | 283 |

### `02-state.js`

| 심볼 | 줄 |
|---|---:|
| `_JOSA_DIGIT_JONG` | 14 |
| `josa` | 15 |
| `SAVE_KEY` | 26 |
| `TICKET_REGEN_MS` | 27 |
| `G` | 29 |
| `gameSpeed` | 67 |
| `gameSkipped` | 68 |
| `inningSkip` | 69 |
| `sleep` | 75 |
| `rand` | 79 |
| `choice` | 80 |
| `COMMON_NAV_SCREENS` | 87 |
| `COMMON_NAV_MAP` | 88 |
| `commonNavMarkup` | 89 |
| `ensureCommonNavs` | 103 |
| `navVisibleFor` | 115 |
| `syncCommonNav` | 116 |
| `blankBatter` | 125 |
| `blankPitcher` | 126 |
| `initLiveBox` | 127 |
| `boxFindBatter` | 128 |
| `boxFindPitcher` | 129 |
| `recordLiveSteal` | 130 |
| `recordLiveAtBat` | 131 |
| `fmtIP` | 160 |
| `safeClone` | 161 |
| `sampleNames` | 164 |
| `_recNameMap` | 174 |
| `recordNameMap` | 175 |
| `migrateRecordNames` | 189 |
| `makeSampleRecord` | 213 |
| `CARD_MIGRATE_V111` | 230 |
| `migId` | 231 |
| `knownCardId` | 236 |
| `sanitizeCardRefs` | 237 |
| `migrateProfileToV111` | 268 |
| `_saveTimer` | 287 |
| `saveGame` | 288 |
| `markSave` | 319 |
| `applyProfile` | 320 |
| `loadGame` | 359 |
| `resetSave` | 363 |
| `ticketTick` | 366 |
| `ticketRemainMs` | 378 |
| `ticketRemainText` | 385 |
| `_tixTimer` | 393 |
| `startTicketTimer` | 394 |
| `persistHistory` | 405 |
| `loadHistory` | 406 |
| `recordNamesKnown` | 419 |
| `seedHistory` | 429 |
| `saveGameRecord` | 430 |
| `recordDate` | 437 |
| `openRecords` | 438 |
| `renderRecordsTierBadge` | 440 |
| `renderRecordList` | 455 |
| `closeRecordDetail` | 456 |
| `recordPressFx` | 459 |
| `openRecordDetail` | 466 |
| `renderLineScore` | 471 |
| `sumStat` | 474 |
| `renderBoxSummary` | 489 |
| `batterTable` | 491 |
| `renderBatterTables` | 492 |
| `pitcherTable` | 493 |
| `renderPitcherTables` | 494 |
| `switchBoxTab` | 500 |
| `buildLineScoreHTML` | 511 |
| `buildNoteGridHTML` | 517 |
| `ensureCareer` | 529 |
| `careerBlankBat` | 552 |
| `careerBlankPit` | 553 |
| `cardIdByName` | 556 |
| `careerEntry` | 562 |
| `accumulateCareer` | 572 |
| `updateBestRecords` | 613 |
| `currentStreak` | 633 |
| `closeSeason` | 641 |
| `avg` | 666 |
| `era` | 667 |
| `fmtAvg` | 668 |
| `fmtIP` | 669 |
| `_recSeasonTab` | 673 |
| `renderCareerSections` | 675 |
| `careerTeamHTML` | 687 |
| `seasonBlockHTML` | 707 |
| `seasonStatRow` | 736 |
| `switchSeasonTab` | 748 |
| `bestBlockHTML` | 751 |
| `careerLeadersHTML` | 771 |
| `playerCareerHTML` | 798 |
| `mvpBatterScore` | 844 |
| `mvpPitcherScore` | 849 |
| `pickMVP` | 856 |
| `cmpKey` | 882 |
| `buildVerdict` | 885 |
| `buildSummaryHTML` | 910 |
| `switchPostGameTab` | 927 |
| `renderPostGameResult` | 944 |
| `currentScreen` | 967 |
| `LBD_BACK_OK` | 974 |
| `_lbdFrom` | 975 |
| `lbdBack` | 976 |
| `goScreen` | 977 |
| `CALLUP_MAX_UP` | 1034 |
| `CALLUP_LOCK_TIER` | 1035 |
| `CALLUP_TIER_CAP` | 1036 |
| `callupCapRank` | 1039 |
| `colEntry` | 1042 |
| `cardUpSteps` | 1043 |
| `callupRemaining` | 1045 |
| `callupLocked` | 1051 |
| `cardState` | 1060 |
| `cardStatKeys` | 1076 |
| `cardStatCapped` | 1078 |
| `cardCanCallup` | 1084 |
| `findCard` | 1088 |

### `03-ui.js`

| 심볼 | 줄 |
|---|---:|
| `applyDemoFixture` | 12 |
| `startGame` | 27 |
| `_heroBusy` | 72 |
| `_tileBusy` | 75 |
| `lbTilePress` | 76 |
| `lbQuick` | 90 |
| `HERO_CF_COLORS` | 136 |
| `HERO_CF_LAYERS` | 137 |
| `startHeroAmbient` | 141 |
| `LB_EV` | 173 |
| `lbEvGo` | 174 |
| `lbEvArm` | 186 |
| `startLobbyEvents` | 193 |
| `stopLobbyEvents` | 242 |
| `LB_NOTICE_MAIL` | 253 |
| `lbNoticeBody` | 254 |
| `lbEvTap` | 261 |
| `openLbNotice` | 271 |
| `closeLbNotice` | 308 |
| `stopHeroAmbient` | 316 |
| `lbHeroPress` | 322 |
| `animateNumber` | 338 |
| `coinFloat` | 363 |
| `_lastPts` | 379 |
| `refreshWallet` | 380 |
| `gvFlash` | 395 |
| `emptyState` | 401 |
| `_usObs` | 413 |
| `usSrc` | 414 |
| `usHosts` | 415 |
| `usCloneNode` | 416 |
| `usMorphAttrs` | 421 |
| `usMorphKids` | 429 |
| `usSync` | 439 |
| `usQueue` | 450 |
| `usInit` | 454 |
| `usSnapNow` | 464 |
| `usEnter` | 466 |
| `usPulse` | 475 |
| `usVisibleEl` | 487 |
| `updateLobby` | 494 |
| `LB_TIER_STEP` | 502 |
| `LB_TICKET_MAX` | 503 |
| `TIER_CLASS` | 505 |
| `TIER_CLASS_ALL` | 507 |
| `applyTierClass` | 508 |
| `LB_MISSIONS` | 513 |
| `updateSegFlow` | 526 |
| `lbToday` | 544 |
| `lbResetRemainText` | 550 |
| `lbDaily` | 561 |
| `lbWeekly` | 577 |
| `weeklyCanClaim` | 586 |
| `weeklyNextIndex` | 588 |
| `weeklyNextReward` | 592 |
| `weeklyIsFull` | 599 |
| `weeklyProgress` | 600 |
| `weeklyCellState` | 605 |
| `lbDone` | 613 |
| `lbDoneCount` | 618 |
| `KV_SETS` | 629 |
| `kvSetKey` | 662 |
| `LB` | 667 |
| `kvThumbStyle` | 1216 |
| `kvOptionHTML` | 1224 |
| `setKeyVisual` | 1230 |
| `_tierRankKey` | 1251 |
| `refreshTierRankBadge` | 1252 |
| `lobbyAdTicket` | 1267 |
| `openTicketBuy` | 1272 |
| `closeTicketBuy` | 1294 |
| `ticketBuyAd` | 1298 |
| `ticketBuyPoints` | 1309 |
| `lobbyRecords` | 1318 |
| `lobbyFocusMission` | 1322 |
| `renderWeeklyMini` | 1328 |
| `lobbyClaimDaily` | 1370 |
| `claimWeekly` | 1402 |
| `claimFxTarget` | 1471 |
| `claimFxBox` | 1480 |
| `spawnClaimBurst` | 1485 |
| `playClaimFx` | 1529 |
| `rewardSparkHTML` | 1553 |
| `openRewardModal` | 1572 |
| `closeRewardModal` | 1593 |
| `_msTab` | 1603 |
| `openMission` | 1604 |
| `switchMissionTab` | 1608 |
| `renderMissionScreen` | 1617 |
| `missionDailyHTML` | 1638 |
| `missionWeeklyHTML` | 1665 |
| `addToCollection` | 1695 |
| `openCol` | 1703 |
| `playTabFx` | 1710 |
| `colTabButtons` | 1719 |
| `colTabByKey` | 1720 |
| `restoreColTab` | 1725 |
| `openCardDetail` | 1739 |
| `openSettings` | 1885 |
| `openSettingsLegacy` | 1886 |
| `closeSettings` | 1921 |
| `toggleSetting` | 1922 |
| `confirmResetSave` | 1931 |
| `_pfTab` | 1946 |
| `openProfile` | 1947 |
| `closeProfile` | 1961 |
| `switchProfileTab` | 1966 |
| `renderProfileModal` | 1968 |
| `avatarNodeHTML` | 1984 |
| `profileMainHTML` | 1991 |
| `setAvatar` | 2023 |
| `profileTitleHTML` | 2030 |
| `setTitle` | 2044 |
| `profileSettingsHTML` | 2054 |
| `profileMasterHTML` | 2086 |
| `openTierInfo` | 2092 |
| `closeTierInfo` | 2155 |
| `openTeamInfo` | 2159 |
| `closeTeamInfo` | 2209 |
| `_cuTarget` | 2214 |
| `_cuQty` | 2215 |
| `openTrainingFor` | 2217 |
| `closeCardTrainModal` | 2224 |
| `_cuGainExp` | 2226 |
| `_cuProject` | 2236 |
| `_renderCardTrainModal` | 2253 |
| `_cuStep` | 2329 |
| `doCardTraining` | 2336 |
| `closeModalFx` | 2400 |
| `closeCardDetail` | 2412 |
| `_trainQty` | 2417 |
| `_trainTierFilter` | 2418 |
| `_trainTierOpts` | 2419 |
| `_ucHealStuckCallup` | 2423 |
| `openTrainingForUC` | 2434 |
| `_trainProjected` | 2443 |
| `_trainCanAdd` | 2461 |
| `_trainSelectAll` | 2466 |
| `_renderTrainingModal` | 2489 |
| `_rerenderTrainMats` | 2596 |
| `_trainRowTap` | 2604 |
| `_trainQtyAdj` | 2614 |
| `_setTrainFilter` | 2628 |
| `_openTrainTierSheet` | 2633 |
| `closeOptionSheet` | 2651 |
| `openOptionSheet` | 2657 |
| `closeTrainingModal` | 2749 |
| `_simulateStatGain` | 2758 |
| `doTraining` | 2770 |
| `_showTrainResult` | 2832 |
| `CALLUP_FX_TL` | 2871 |
| `CALLUP_FX_STAGES` | 2877 |
| `CALLUP_FX_SAFETY_MS` | 2878 |
| `CALLUP_FX_CLOSE_GUARD_MS` | 2879 |
| `CALLUP_FX_OPEN_GUARD_MS` | 2880 |
| `_callupFxEnd` | 2881 |
| `callupFxBand` | 2883 |
| `_cuxRgb` | 2887 |
| `_cuxEsc` | 2892 |
| `playCallupFx` | 2895 |
| `userCharCallupCutscene` | 3049 |
| `filterCol` | 3072 |
| `showColTeamsTab` | 3084 |
| `renderColTeamsTab` | 3094 |
| `goColTeam` | 3116 |
| `filterColTeam` | 3123 |
| `renderColTeams` | 3128 |
| `_shopCat` | 3145 |
| `SHOP_CATS` | 3146 |
| `AD_CARD_PRICE` | 3149 |
| `SHOP_SUBCATS` | 3150 |
| `_shopCache` | 3151 |
| `_shopRevision` | 3152 |
| `ownsStadium` | 3153 |
| `_stadThumb` | 3155 |
| `openStadiumPreview` | 3160 |
| `parkPanelHTML` | 3182 |
| `closeStadiumPreview` | 3202 |
| `shopStateKey` | 3204 |
| `openShop` | 3205 |
| `renderShopCats` | 3210 |
| `shopCat` | 3214 |
| `buildShopBodyHTML` | 3221 |
| `renderShopBody` | 3267 |
| `invalidateShopCache` | 3276 |
| `buyAdCard` | 3278 |
| `toggleAdCard` | 3296 |
| `buyDeckSlot` | 3306 |
| `prewarmShop` | 3325 |
| `gameConfirm` | 3334 |
| `gameToast` | 3350 |
| `buyStadium` | 3363 |
| `equipStadiumFromShop` | 3378 |
| `showColItems` | 3381 |
| `renderColItems` | 3392 |
| `toggleEquipStadium` | 3412 |
| `renderCol` | 3418 |
| `POS_SPRITE` | 3453 |
| `buildPosSprites` | 3454 |
| `cardSprite` | 3473 |
| `cardSpriteImg` | 3485 |
| `cardHTML` | 3496 |
| `lastGachaUseAd` | 3531 |
| `lastGachaCount` | 3532 |
| `renderGachaRates` | 3534 |
| `rollGachaTier` | 3556 |
| `rollGachaCard` | 3573 |
| `GACHA_HYPE` | 3583 |
| `playGachaPreFx` | 3599 |
| `doGacha` | 3646 |
| `repeatGacha` | 3662 |
| `applyGachaResult` | 3666 |
| `GV_HI_TIERS` | 3692 |
| `showGachaResult` | 3693 |
| `deckPoolSort` | 3757 |
| `deckPoolTeam` | 3758 |
| `DECK_SORT_LABELS` | 3759 |
| `changeDeckSort` | 3760 |
| `closeDeckSortMenu` | 3761 |
| `openDeckSortMenu` | 3762 |
| `cloneDeckShape` | 3770 |
| `ensureDeckSystem` | 3771 |
| `getActiveDeck` | 3772 |
| `renderDeckSelector` | 3773 |
| `openDeckSlotShop` | 3774 |
| `selectDeckForEdit` | 3775 |
| `setFirstTeamDeck` | 3781 |
| `openDeck` | 3783 |
| `adjustDeckPoolHeight` | 3784 |
| `deckFitBoard` | 3799 |
| `isPitcherSlot` | 3815 |
| `slotDomId` | 3816 |
| `deckCardId` | 3817 |
| `setSlotCard` | 3823 |
| `deckUsedIds` | 3829 |
| `deckIsComplete` | 3830 |
| `deckSlotList` | 3832 |
| `updateDeckSlots` | 3842 |
| `_deckFxArmed` | 3876 |
| `deckFxReduce` | 3877 |
| `deckSlotFx` | 3878 |
| `_deckSaved` | 3894 |
| `deckSig` | 3895 |
| `deckSnapSigs` | 3896 |
| `deckMarkSaved` | 3897 |
| `deckSaveState` | 3898 |
| `_trayOpen` | 3916 |
| `deckTrayMode` | 3917 |
| `deckTrayOpen` | 3918 |
| `deckSlotCardId` | 3922 |
| `deckTraySync` | 3923 |
| `deckTrayClose` | 3924 |
| `deckTrayCards` | 3925 |
| `deckTrayRender` | 3926 |
| `deckTrayControls` | 3950 |
| `deckRevealTray` | 3965 |
| `deckTrayTap` | 3975 |
| `deckTrayDrop` | 3976 |
| `deckSlotKey` | 3977 |
| `deckCardFits` | 3978 |
| `deckTrayEdgeScroll` | 3981 |
| `deckBundleWheel` | 4070 |
| `deckFxClear` | 4081 |
| `deckPoolFx` | 4084 |
| `_fxOpen` | 4107 |
| `_fxPrevSets` | 4108 |
| `_fxPrevAdIn` | 4109 |
| `fxAllOpen` | 4110 |
| `fxApplyOpen` | 4118 |
| `toggleFxAll` | 4136 |
| `toggleFxItem` | 4143 |
| `fxDetailHTML` | 4149 |
| `deckFxData` | 4161 |
| `deckFxStatGroups` | 4189 |
| `fxSetInnerHTML` | 4212 |
| `fxSetRowHTML` | 4221 |
| `fxParkRowHTML` | 4224 |
| `fxAdInnerHTML` | 4238 |
| `fxAdRowHTML` | 4247 |
| `fxFullHTML` | 4251 |
| `syncKeyedList` | 4268 |
| `fxEnsureSkeleton` | 4350 |
| `fxEnsureDetailSkeleton` | 4362 |
| `updateTeamSetPanel` | 4373 |
| `deckRevealPool` | 4488 |
| `deckSlotChip` | 4517 |
| `DECK_OUT_MS` | 4521 |
| `_deckOutLast` | 4522 |
| `removeFromDeck` | 4523 |
| `setActivePool` | 4544 |
| `bindChipEdgeFade` | 4596 |
| `updateChipEdgeFade` | 4609 |
| `renderDeckTeamChips` | 4615 |
| `scrollChipIntoView` | 4634 |
| `filterDeckPoolTeam` | 4642 |
| `selectFromPool` | 4648 |
| `saveDeck` | 4669 |
| `adCallback` | 4679 |
| `adInterval` | 4680 |
| `showAd` | 4681 |
| `_battleStarting` | 4714 |
| `startBattle` | 4715 |
| `startMatching` | 4755 |
| `showFaceoff` | 4786 |
| `generateAIDeck` | 4812 |

### `04-engine.js`

| 심볼 | 줄 |
|---|---:|
| `ERROR_RATE` | 18 |
| `WILD_THROW_RATE` | 19 |
| `ERROR_FLAVOUR` | 22 |
| `rollErrorType` | 23 |
| `simulateAtBat` | 26 |
| `RUNNER_SEQ` | 52 |
| `toRunner` | 53 |
| `applyHit` | 61 |
| `TP_RATE` | 112 |
| `tryTriplePlay` | 115 |
| `applyDpRunnerPlays` | 133 |
| `advanceRunnersOnOut` | 150 |
| `simulateHalfInning` | 180 |
| `simulateFullGame` | 321 |
| `PP_COURSE` | 376 |
| `PP_COURSES` | 381 |
| `ppClamp` | 382 |
| `ppResolvePitch` | 384 |
| `ppResolveContact` | 405 |
| `ppRunAtBat` | 414 |
| `simulateOneAB` | 430 |
| `evalSpecialLive` | 560 |
| `mgDrawFrame` | 583 |
| `PICKOFF_BG_SRC` | 593 |
| `PICKOFF_BG` | 594 |
| `pickoffMinigame` | 600 |
| `teamStatSum` | 687 |
| `moraleAtkBuff` | 694 |
| `moraleDefBuff` | 695 |
| `updateMoraleHUD` | 696 |
| `hideMoraleTip` | 710 |
| `showMoraleTip` | 711 |
| `benchBanner` | 727 |
| `benchClearMinigame` | 737 |
| `benchClearWarning` | 822 |
| `runBenchClearing` | 868 |
| `benchClearRoll` | 884 |
| `benchClearFight` | 890 |
| `benchClearApply` | 901 |
| `processSteal` | 912 |
| `handleSteal` | 939 |
| `playStealEvent` | 979 |
| `aiTactic` | 1012 |
| `_pendingSkipResolve` | 1062 |
| `chooseTactic` | 1065 |
| `choosePitch` | 1128 |
| `availBullpen` | 1183 |
| `subAvailable` | 1185 |
| `doSubstitute` | 1190 |
| `updateSubBtn` | 1200 |
| `_tacticView` | 1209 |
| `_tacticFolded` | 1210 |
| `showGameHud` | 1213 |
| `_hudPop` | 1220 |
| `updateHudScore` | 1227 |
| `updateHudNames` | 1247 |
| `updateHudStatus` | 1251 |
| `updateHudCount` | 1257 |
| `tacticShrink` | 1264 |
| `tacticExpand` | 1268 |
| `toggleTacticFold` | 1273 |
| `CW_MIN_LINES` | 1312 |
| `FIELD_MIN_RATIO` | 1317 |
| `fieldMinPx` | 1318 |
| `_tacFoldPending` | 1337 |
| `_tacNoShrinkUntil` | 1338 |
| `_tacAnchoring` | 1339 |
| `FIELD_DEFAULT_RATIO` | 1340 |
| `TACTIC_VIEW_PANEL_FLOOR` | 1345 |
| `_fieldH` | 1346 |
| `_lastGameH` | 1347 |
| `_panelNeed` | 1348 |
| `_layoutTacticView` | 1349 |
| `_fieldUser` | 1350 |
| `_panelReserve` | 1351 |
| `_panelApplied` | 1352 |
| `_tacRO` | 1353 |
| `_layoutBusy` | 1354 |
| `cwLineHeight` | 1357 |
| `_colTgtF` | 1369 |
| `applyColumnHeights` | 1370 |
| `_padTgt` | 1418 |
| `setColPad` | 1419 |
| `setColH` | 1448 |
| `_boxPrevH` | 1456 |
| `animateBoxHeight` | 1457 |
| `syncCwHeight` | 1493 |
| `layoutGameColumn` | 1510 |
| `cwSetUserHeight` | 1834 |
| `cwSetUserHeightInner` | 1838 |
| `cwGetUserHeight` | 1846 |
| `syncTacticSpacing` | 1853 |
| `clampCommentary` | 1854 |
| `fitGameColumn` | 1855 |
| `_tacSyncQueued` | 1857 |
| `queueTacticSync` | 1858 |
| `scheduleTacticSync` | 1863 |
| `watchTacticPanel` | 1867 |
| `tacBodyNat` | 1888 |
| `tacBodySetH` | 1910 |
| `_tacSwapRaf` | 1934 |
| `tacticContentSwap` | 1936 |
| `showTacticPanel` | 1957 |
| `lockTacticPanel` | 1980 |
| `applyTacticFold` | 1988 |
| `applyTacticFoldInner` | 1997 |
| `openSubMenu` | 2016 |
| `confirmSub` | 2026 |
| `closeSubMenu` | 2038 |
| `maybeAISub` | 2041 |
| `choosePitchGuess` | 2053 |
| `MASTER` | 2083 |
| `MASTER_CASES` | 2085 |
| `masterFeasible` | 2111 |
| `masterTake` | 2129 |
| `masterTerm` | 2140 |
| `_masterTermRaw` | 2146 |
| `currentBasesOuts` | 2166 |
| `MASTER_USER` | 2177 |
| `toggleUserMasterPanel` | 2179 |
| `closeUserMaster` | 2191 |
| `_umRow` | 2193 |
| `_umBtn` | 2198 |
| `renderUserMasterInto` | 2204 |
| `renderUserMasterPanel` | 2209 |
| `userMasterBodyHTML` | 2215 |
| `_umRefresh` | 2324 |
| `umSet` | 2332 |
| `umAdd` | 2342 |
| `umFullTicket` | 2343 |
| `umTicketTimer` | 2344 |
| `umTier` | 2345 |
| `umResetRecord` | 2350 |
| `umMission` | 2351 |
| `umDailyReset` | 2359 |
| `umDailyAll` | 2363 |
| `umDailyUnclaim` | 2364 |
| `umSeasonAll` | 2366 |
| `umSeasonClaimAll` | 2375 |
| `umSeasonUnclaim` | 2387 |
| `umSeasonReset` | 2394 |
| `umMailReset` | 2395 |
| `umWeeklyReset` | 2397 |
| `umWeeklyToday` | 2398 |
| `umWeeklyAdvance` | 2399 |
| `umWeeklyNearEnd` | 2400 |
| `umGacha` | 2401 |
| `umGiveAllCards` | 2402 |
| `umClearCards` | 2409 |
| `umUnlockStadiums` | 2410 |
| `umResetSave` | 2411 |
| `toggleMasterPanel` | 2417 |
| `renderMasterPanel` | 2427 |
| `masterWhy` | 2455 |
| `masterArm` | 2459 |
| `masterDisarm` | 2466 |
| `playAtBatLive` | 2468 |
| `scoreFlash` | 2760 |
| `playHalfLive` | 2780 |

### `05-playback.js`

| 심볼 | 줄 |
|---|---:|
| `gamePlaying` | 10 |
| `startGamePlay` | 12 |
| `setSpeed` | 101 |
| `toggleAutoTactic` | 108 |
| `skipGame` | 126 |
| `skipInning` | 147 |
| `updateSbStatus` | 162 |
| `updateCount` | 178 |
| `decideFinalCount` | 186 |
| `buildPitchSeq` | 203 |
| `animatePitchLight` | 220 |
| `animateHBPPitch` | 228 |
| `countBuildup` | 292 |
| `fillFinalScoreboard` | 342 |
| `_playGen` | 359 |
| `playGame` | 360 |

### `06-character-pack.js`

| 심볼 | 줄 |
|---|---:|
| `CHARACTER_PACK` | 2 |

### `06-maps-reg.js`

| 심볼 | 줄 |
|---|---:|
| `C9_MAP_REG` | 9 |

### `06-maps.js`

| 심볼 | 줄 |
|---|---:|
| `C9Maps` | 19 |

### `06-render.js`

| 심볼 | 줄 |
|---|---:|
| `FW` | 13 |
| `PLATE` | 15 |
| `MOUND` | 16 |
| `BASEPT` | 17 |
| `FENCE_RP` | 27 |
| `FHOME` | 28 |
| `STADIUM` | 33 |
| `BALL_IMG` | 34 |
| `FX_IMG` | 36 |
| `FULLCOUNT_IMG` | 45 |
| `curFullCount` | 46 |
| `_fcShownThisAB` | 47 |
| `curFx` | 48 |
| `pushedFx` | 49 |
| `curBanner` | 50 |
| `floats` | 51 |
| `STADIUMS` | 59 |
| `STADIUM_ORDER` | 70 |
| `BG_W` | 71 |
| `BG_SPR_K` | 72 |
| `BG_PLAYER_TOP` | 73 |
| `bgScale` | 74 |
| `STADIUM_IMGS` | 75 |
| `STADIUM_KEY` | 76 |
| `_mapX0` | 79 |
| `refreshMapBounds` | 80 |
| `stadiumImg` | 89 |
| `preloadStadiums` | 98 |
| `refitField` | 99 |
| `setStadium` | 100 |
| `applyStadiumConfig` | 106 |
| `BASE_GEOM` | 124 |
| `STADIUM_GEOM` | 131 |
| `FIELDER_TUNE` | 150 |
| `deriveFielders` | 155 |
| `applyFieldGeometry` | 201 |
| `FIELDER_IDS` | 242 |
| `FNAME_KO` | 243 |
| `FPOS_KO` | 245 |
| `TEAMPAL` | 249 |
| `SKIN` | 253 |
| `DIRV` | 256 |
| `BASE_PATH_M` | 270 |
| `PITCH_DIST_M` | 271 |
| `PLAY_TIME_SCALE` | 281 |
| `FIELD_UX` | 282 |
| `refreshFieldMetric` | 283 |
| `fieldMetres` | 296 |
| `metresBetween` | 297 |
| `beyondM` | 301 |
| `travelMs` | 306 |
| `STAT_MIN` | 320 |
| `statNorm` | 321 |
| `THROW_MPS_MIN` | 325 |
| `throwMps` | 326 |
| `RUN_MPS_MIN` | 331 |
| `runMps` | 332 |
| `RUN_STANDING_START` | 334 |
| `pitchMps` | 336 |
| `actorStat` | 339 |
| `fielderRole` | 340 |
| `cv` | 344 |
| `cvW` | 345 |
| `runTick` | 346 |
| `CAMERA_BASE_REF_ZOOM` | 348 |
| `CAM_IDLE_ZOOM` | 349 |
| `PC_IDLE_ZOOM` | 362 |
| `idleZoom` | 363 |
| `userZoom` | 366 |
| `_baseScale` | 367 |
| `_forceResync` | 368 |
| `ZOOM_MIN` | 369 |
| `SC` | 379 |
| `PACK_DIRECTIONS` | 398 |
| `PACK_DIR` | 399 |
| `CHARACTER_IMAGES` | 400 |
| `SPRITES` | 401 |
| `SPR_K` | 406 |
| `BATTER_BODY_SCALE` | 417 |
| `BATTER_ANCHOR_BODY_SCALE` | 422 |
| `PACK_REG_X` | 443 |
| `clipRegX` | 444 |
| `clipBodyScale` | 445 |
| `BODY_SCALE_BLEND_MS` | 453 |
| `packFrame` | 454 |
| `packTexture` | 455 |
| `MIN_CEL_MS` | 470 |
| `PHASE_WARP` | 471 |
| `PACK_TIMELINE` | 482 |
| `FIELD_CATCH_CELS` | 509 |
| `FIELD_CATCH_MS` | 510 |
| `RUNNER_SLIDE_MS` | 511 |
| `BATTER_IDLE_MS` | 545 |
| `clipMinMs` | 560 |
| `packClipFrame` | 561 |
| `setupSprites` | 568 |
| `bakeSprites` | 584 |
| `actorKind` | 589 |
| `actClipKey` | 601 |
| `HARD_CEL_MS` | 619 |
| `actWallMs` | 629 |
| `DIVE_M` | 645 |
| `DIVE_TRAVEL_FRAC` | 646 |
| `DIVE_AIM_MAX_M` | 658 |
| `lungeGameMs` | 660 |
| `actAtAim` | 666 |
| `_groundLunge` | 673 |
| `lungeIntoDive` | 681 |
| `playAct` | 705 |
| `actAt` | 713 |
| `SPRITE_FR` | 717 |
| `RUN_CYCLE_M` | 749 |
| `RUN_CYCLE_MIN_MS` | 755 |
| `MOVING_EPS_M` | 767 |
| `STAND_MAX_MPS` | 770 |
| `MOVING_HOLD_MS` | 771 |
| `advanceRunPhase` | 772 |
| `actorPackPose` | 809 |
| `drawSlideDust` | 882 |
| `drawSprite` | 906 |
| `D2R` | 984 |
| `fpt` | 985 |
| `fenceR` | 986 |
| `fencePt` | 990 |
| `FOUL_DEPTH_M` | 1008 |
| `fairWindow` | 1009 |
| `capFoulDepth` | 1015 |
| `clampToField` | 1028 |
| `FOUL_OUT_DEG` | 1074 |
| `OUTFIELD_IDS` | 1075 |
| `foulLineDeg` | 1076 |
| `clampToPlayable` | 1080 |
| `_uzTarget` | 1094 |
| `_uzWanted` | 1098 |
| `refreshViewZoomBounds` | 1099 |
| `effectiveViewZoom` | 1126 |
| `manualViewZoom` | 1131 |
| `panLimits` | 1134 |
| `canPanView` | 1140 |
| `stepUserZoom` | 1141 |
| `applyUserZoom` | 1153 |
| `setUserZoom` | 1161 |
| `zoomIn` | 1175 |
| `zoomOut` | 1176 |
| `resetView` | 1178 |
| `updateZoomUI` | 1179 |
| `bindZoomGestures` | 1187 |
| `bakeField` | 1225 |
| `TX` | 1236 |
| `TY` | 1237 |
| `camZoom` | 1240 |
| `camLegacy` | 1241 |
| `_layoutScaleComp` | 1248 |
| `layoutScaleCompNow` | 1249 |
| `armLayoutScaleComp` | 1257 |
| `_camNeedsInit` | 1263 |
| `_cz0` | 1264 |
| `_camTgtZ` | 1265 |
| `tweenCamera` | 1266 |
| `resetCamera` | 1274 |
| `camToActor` | 1286 |
| `playErrorFx` | 1291 |
| `_camIdleOn` | 1302 |
| `camIdlePoint` | 1303 |
| `camSettleIdle` | 1327 |
| `CATCHER_HOME_TOL` | 1345 |
| `awaitCatcherHome` | 1346 |
| `camToIdle` | 1359 |
| `camFollowBall` | 1379 |
| `updateCamera` | 1402 |
| `visibleTopOverlays` | 1416 |
| `topOverlayHCss` | 1435 |
| `_bufLockUntil` | 1446 |
| `fieldBufPrealloc` | 1447 |
| `syncSize` | 1483 |
| `drawShadow` | 1663 |
| `LBL_ATK_BG` | 1677 |
| `_lblView` | 1678 |
| `drawLabel` | 1679 |
| `drawBat` | 1740 |
| `drawBall` | 1751 |
| `drawScene` | 1773 |
| `drawFx` | 1948 |
| `triggerFullCount` | 1992 |
| `drawFullCount` | 2003 |
| `drawBanner` | 2036 |
| `plateFloatLift` | 2078 |
| `computePlateLift` | 2081 |
| `sparks` | 2093 |
| `SPARK_N` | 2094 |
| `burstSparks` | 2095 |
| `drawSparks` | 2099 |
| `drawFloats` | 2128 |
| `triggerFx` | 2152 |
| `triggerBanner` | 2167 |
| `FLOAT_LANE_U` | 2181 |
| `FLOAT_LANE_V` | 2186 |
| `FLOAT_SCALE` | 2196 |
| `floatText` | 2197 |
| `errorFloat` | 2217 |
| `fxForSpecial` | 2227 |
| `applySpecial` | 2247 |
| `applyFloat` | 2262 |
| `loop` | 2280 |
| `_tweens` | 2313 |
| `easeIO` | 2314 |
| `easeOut` | 2315 |
| `easeIn` | 2316 |
| `easeLinear` | 2318 |
| `ACC_FRAC` | 2325 |
| `easeStart` | 2326 |
| `stopTweens` | 2331 |
| `tweenTo` | 2350 |
| `bounceZ` | 2380 |
| `ballArc` | 2387 |
| `updateTweens` | 2403 |
| `dirOf` | 2429 |
| `faceIdle` | 2435 |
| `faceActor` | 2439 |
| `BOX_X_M` | 2462 |
| `BOX_OUT_U` | 2466 |
| `boxXY` | 2467 |
| `BOX_X_OFF` | 2471 |
| `WALKUP_SCREEN_MPS` | 2486 |
| `walkupMs` | 2487 |
| `WALKUP_FROM` | 2490 |
| `_walkUpSeq` | 2492 |
| `stepIntoBox` | 2493 |
| `clipPhaseEndFrac` | 2508 |
| `CATCHER_MAX_SCREEN_MPS` | 2524 |
| `CATCHER_MAX_MOVE_MS` | 2540 |
| `moveActor` | 2541 |
| `setBall` | 2593 |
| `runActor` | 2601 |
| `throwArc` | 2612 |
| `HIT_MPS` | 2627 |
| `hitFlightMs` | 2628 |
| `hitArc` | 2631 |
| `throwFrom` | 2648 |
| `BASE_COVER_ID` | 2691 |
| `coverBase` | 2692 |
| `holdBall` | 2719 |
| `releaseBall` | 2738 |
| `HELD_FOLLOW_MAX_M` | 2740 |
| `followHeldBall` | 2741 |
| `fumbleBeat` | 2782 |
| `FILL_IDLE_MAX_MS` | 2812 |
| `_fillHolder` | 2813 |
| `FILL_KEEP_OUT_M` | 2828 |
| `_fillKeep` | 2829 |
| `fillKeepFor` | 2830 |
| `inFillKeepOut` | 2840 |
| `leadRunnerPoint` | 2847 |
| `shortHopBeat` | 2859 |
| `overThrowTarget` | 2891 |
| `overThrowBeat` | 2917 |
| `juggleBeat` | 2934 |
| `setFeetBeat` | 2950 |
| `fillUntilRunners` | 2961 |
| `releaseBase` | 2990 |
| `SLIDE_M` | 2998 |
| `RUNNER_LEAD_FRAC` | 3002 |
| `ACTOR_VIEW_MARGIN_PX` | 3014 |
| `clampToIdleView` | 3015 |
| `ACTOR_CLAMP_MARGIN` | 3029 |
| `ACTOR_DEG_INSET` | 3032 |
| `slideIntoBase` | 3033 |
| `FIELDER_RETURN_WAIT_MS` | 3073 |
| `_ofReturning` | 3074 |
| `_ofAnyReturning` | 3079 |
| `awaitOutfieldReturn` | 3080 |
| `snapFieldersHome` | 3086 |
| `setFieldDefense` | 3098 |
| `resetRunners` | 3144 |
| `clearRunners` | 3151 |
| `clearRunnersGraceful` | 3159 |
| `HOLD_RETURN_WAIT_MS` | 3184 |
| `_returnOne` | 3185 |
| `returnFielders` | 3207 |
| `_returnOneNow` | 3210 |
| `resetFieldVisual` | 3245 |
| `BASE_OCC_OFF` | 3258 |
| `occXY` | 3259 |
| `applyFielderRunnerShift` | 3267 |
| `setRunnersToBases` | 3296 |
| `updateBasesFromEvent` | 3310 |
| `gameSfx` | 3315 |
| `PITCH_CLIP_MS` | 3324 |
| `SWING_CLIP_MS` | 3325 |
| `CATCH_CLIP_MS` | 3326 |
| `CATCH_RECEIVE_MS` | 3331 |
| `PITCH_RELEASE_MS` | 3334 |
| `SWING_CONTACT_MS` | 3335 |
| `SWING_FOLLOW_MS` | 3336 |
| `LEADOFF_FRAC` | 3346 |
| `LEADOFF_MPS` | 3347 |
| `_leadSeq` | 3355 |
| `leadOffRunners` | 3356 |
| `returnLeadRunners` | 3385 |
| `swingBat` | 3412 |
| `animatePackPitch` | 3435 |
| `HBP_STOP_MS` | 3555 |
| `hbpImpact` | 3556 |
| `animateHBPBeat` | 3618 |
| `animatePitch` | 3627 |
| `animateStrikeout` | 3628 |
| `_resComm` | 3699 |
| `armResultComm` | 3700 |
| `flushResultComm` | 3701 |
| `animateGroundOut` | 3705 |
| `animateDoublePlay` | 3958 |
| `animateFlyOut` | 4126 |
| `errorGrade` | 4453 |
| `errorFielderPool` | 4462 |
| `animateError` | 4466 |
| `LANE_M` | 4591 |
| `LANE_AT` | 4592 |
| `laneOffsetToFoul` | 4593 |
| `walkPath` | 4602 |
| `animateBatterAdvance` | 4639 |
| `animateRunnersAfterHit` | 4674 |
| `nearestFielder` | 4710 |
| `RELAY_FROM_M` | 4728 |
| `ballHolderId` | 4729 |
| `_ballHomeJob` | 4747 |
| `startBallHome` | 4748 |
| `awaitBallHome` | 4752 |
| `BALL_PICKUP_M` | 4766 |
| `fetchBallIfLoose` | 4767 |
| `ballHomeTargetId` | 4794 |
| `relayCutId` | 4802 |
| `returnBallToPitcher` | 4813 |
| `advanceRunnersStep` | 4848 |
| `animateWildThrow` | 4879 |
| `animateHit` | 4957 |
| `getTempRunner` | 5256 |
| `placeBallAtPlate` | 5275 |
| `animateSteal` | 5291 |
| `animateStrikeThrowOut` | 5341 |
| `animateStealCaught` | 5366 |
| `animateWalk` | 5423 |
| `_scoredSaid` | 5478 |
| `_pendingScoreFlash` | 5479 |
| `_pendingScoreLeft` | 5480 |
| `flushScoreFlash` | 5487 |
| `drainScoreFlash` | 5496 |
| `_creditedScorers` | 5500 |
| `scoreAtHome` | 5501 |
| `blinkOutActor` | 5521 |
| `playEvent` | 5535 |
| `initCanvas` | 5820 |
| `COMM_BURST_MS` | 5858 |
| `COMM_GAP_MS` | 5859 |
| `COMM_MAX_Q` | 5860 |
| `_commQ` | 5861 |
| `_commAppend` | 5862 |
| `_commFlush` | 5872 |
| `_commDrain` | 5876 |
| `addComm` | 5883 |
| `fieldUserSized` | 5895 |
| `fenceFitFieldH` | 5904 |
| `fenceMinFieldH` | 5931 |
| `fieldBounds` | 5955 |
| `layoutGame` | 5960 |

### `07-main.js`

| 심볼 | 줄 |
|---|---:|
| `showResult` | 10 |
| `refreshRematchBtn` | 62 |
| `rematchNow` | 79 |
| `tierRank2` | 96 |
| `playGameEndFx` | 109 |
| `playTierChangeFx` | 225 |
| `playTierUpFx` | 288 |
| `openLiveScoreboard` | 294 |
| `bindLiveScoreboard` | 319 |
| `updateTier` | 331 |
| `rankTick` | 338 |
| `rankApplyChallenger` | 360 |
| `rankClaimFirstReward` | 375 |
| `rankRewardToast` | 382 |
| `confettiBurst` | 387 |

### `08-audio.js`

| 심볼 | 줄 |
|---|---:|
| `SFX` | 17 |

### `09-bgm.js`

| 심볼 | 줄 |
|---|---:|
| `BGM` | 21 |

### `10-gate.js`

| 심볼 | 줄 |
|---|---:|
| `TAP_GATE` | 20 |
| `reducedMotion` | 21 |
| `openingQueue` | 24 |

### `11-devtools.js`

| 심볼 | 줄 |
|---|---:|
| `DEV_TOOLS` | 17 |
| `DevTools` | 19 |

### `12-leaderboard.js`

| 심볼 | 줄 |
|---|---:|
| `LB_BOARDS` | 30 |
| `LB_QUAL_PA_PER_GAME` | 54 |
| `LB_QUAL_PA_MIN` | 55 |
| `LB_QUAL_OUTS_PER_GAME` | 56 |
| `LB_QUAL_OUTS_MIN` | 57 |
| `LB_LEAGUE_AVG` | 64 |
| `LB_LEAGUE_ERA` | 65 |
| `LB_SHRINK_AB` | 66 |
| `LB_SHRINK_OUTS` | 67 |
| `LB_PAGE` | 69 |
| `LB_NEAR` | 70 |
| `lbWeekKey` | 73 |
| `lbWeeklyBucket` | 83 |
| `lbAddWeekly` | 89 |
| `lbMyClub` | 98 |
| `lbSetClub` | 99 |
| `lbMyValue` | 109 |
| `lbTeamGames` | 128 |
| `lbQualifyPA` | 129 |
| `lbQualifyOuts` | 130 |
| `lbQualifyInn` | 131 |
| `lbAdjAvg` | 134 |
| `lbAdjEra` | 136 |
| `lbBestQualified` | 145 |
| `lbBestRateStat` | 165 |
| `lbClubScore` | 173 |
| `lbFormat` | 179 |
| `lbIsCumulative` | 186 |
| `lbHigherIsBetter` | 188 |
| `_lbBoard` | 191 |
| `_lbScope` | 196 |
| `_lbReq` | 197 |
| `LB_TIER_VIEW` | 198 |
| `openLeaderboard` | 200 |
| `switchLbBoard` | 211 |
| `setLbScope` | 220 |
| `toggleLbNear` | 226 |
| `lbPlayEnter` | 233 |
| `renderLeaderboard` | 244 |
| `scrollLbToMe` | 276 |
| `openLeaderboardAtMe` | 292 |
| `_lbInfoOpen` | 300 |
| `toggleLbInfo` | 305 |
| `lbInfoHTML` | 318 |
| `lbHeadHTML` | 350 |
| `lbRankHTML` | 395 |
| `lbClubHTML` | 423 |
| `lbFootHTML` | 454 |
| `openUserDeck` | 466 |
| `closeUserDeck` | 484 |
| `udTeamCounts` | 494 |
| `udCardHTML` | 505 |
| `userDeckHTML` | 541 |

### `13-season.js`

| 심볼 | 줄 |
|---|---:|
| `SEASON_FIRST` | 27 |
| `seasonDefByNo` | 28 |
| `seasonNoAt` | 37 |
| `seasonDefs` | 42 |
| `SEASON_MISSIONS` | 53 |
| `SEASON_CATS` | 84 |
| `SEASON_HISTORY_MAX` | 85 |
| `seasonBlankStats` | 89 |
| `seasonBoundaryMs` | 95 |
| `seasonFmtDate` | 100 |
| `Season` | 102 |
| `missionSeasonHTML` | 221 |
| `claimSeasonMission` | 261 |

### `14-mailbox.js`

| 심볼 | 줄 |
|---|---:|
| `MAIL_FEED` | 19 |
| `MAIL_TYPES` | 50 |
| `MAIL_ATTACH_KINDS` | 51 |
| `mailValidate` | 54 |
| `_mailItems` | 83 |
| `_mailSeeded` | 84 |
| `_mailOpenId` | 85 |
| `mailEsc` | 87 |
| `mailNow` | 88 |
| `mailRelDate` | 89 |
| `mailExpireText` | 100 |
| `mailAttachText` | 110 |
| `Mailbox` | 121 |
| `openMailbox` | 268 |

### `15-faceoff.js`

| 심볼 | 줄 |
|---|---:|
| `PORTRAITS_HQ` | 72 |
| `faceoffPortraitSrc` | 88 |
| `FO_FACING` | 97 |
| `faceoffFacing` | 98 |
| `FO_MIRROR` | 103 |
| `FO_SLOTS` | 107 |
| `FO_MODES` | 121 |
| `FO_BIG` | 122 |
| `FO_ROLE_ORDER` | 125 |
| `FO_Z_TOP` | 129 |
| `faceoffZOrder` | 130 |
| `faceoffRoster` | 143 |
| `_foEsc` | 153 |
| `faceoffTeamHTML` | 155 |
| `faceoffFitTitle` | 174 |
| `_foStarting` | 192 |
| `faceoffStart` | 193 |
| `renderFaceoff` | 201 |

### `16-flags.js`

| 심볼 | 줄 |
|---|---:|
| `FLAG_DESIGNS` | 15 |
| `FLAG_ASPECT` | 22 |
| `FLAG_TEXT` | 23 |
| `FLAG_ANGLE` | 24 |
| `FLAG_T` | 25 |
| `FLAG_HOLD_STRENGTH` | 26 |
| `flagMode` | 28 |
| `_flagClip` | 34 |
| `_flagArea` | 43 |
| `flagSolveLayout` | 44 |
| `_FLAG_VS` | 97 |
| `_FLAG_FS` | 104 |
| `FlagWipe` | 113 |

### `17-faceoff-fx.js`

| 심볼 | 줄 |
|---|---:|
| `FO_FX` | 18 |
| `FO_PB` | 25 |
| `FO_STREAM` | 26 |
| `fxRand` | 28 |
| `FaceoffFX` | 31 |
| `faceoffWarm` | 541 |

### `api.js`

| 심볼 | 줄 |
|---|---:|
| `AD_GACHA_DAILY_MAX` | 27 |

## 함수 → 위치

| 함수 | 파일 | 줄 |
|---|---|---:|
| `$` | `02-state.js` | 74 |
| `$$` | `03-ui.js` | 668 |
| `_advJob` | `06-render.js` | 5128 |
| `_cc` | `04-engine.js` | 326 |
| `_challengerBoard` | `api.js` | 107 |
| `_challengerQuota` | `api.js` | 100 |
| `_commAppend` | `06-render.js` | 5862 |
| `_commDrain` | `06-render.js` | 5876 |
| `_commFlush` | `06-render.js` | 5872 |
| `_cuGainExp` | `03-ui.js` | 2226 |
| `_cuProject` | `03-ui.js` | 2236 |
| `_cuStep` | `03-ui.js` | 2329 |
| `_cuxEsc` | `03-ui.js` | 2892 |
| `_cuxRgb` | `03-ui.js` | 2887 |
| `_destBaseOf` | `06-render.js` | 4207 |
| `_dv` | `06-render.js` | 4165 |
| `_dx` | `06-render.js` | 1705 |
| `_flagArea` | `16-flags.js` | 43 |
| `_flagClip` | `16-flags.js` | 34 |
| `_foEsc` | `15-faceoff.js` | 153 |
| `_groundLunge` | `06-render.js` | 673 |
| `_hexRGB` | `01-data.js` | 579 |
| `_hudPop` | `04-engine.js` | 1220 |
| `_idOf` | `06-render.js` | 4348 |
| `_lum` | `01-data.js` | 582 |
| `_masterTermRaw` | `04-engine.js` | 2146 |
| `_mstRetry` | `04-engine.js` | 2486 |
| `_ofAnyReturning` | `06-render.js` | 3079 |
| `_ofReturning` | `06-render.js` | 3074 |
| `_openTrainTierSheet` | `03-ui.js` | 2633 |
| `_pick` | `01-data.js` | 790 |
| `_q` | `06-render.js` | 5826 |
| `_rankAccounts` | `api.js` | 76 |
| `_re` | `06-render.js` | 5841 |
| `_relLum` | `01-data.js` | 645 |
| `_renderCardTrainModal` | `03-ui.js` | 2253 |
| `_renderTrainingModal` | `03-ui.js` | 2489 |
| `_rerenderTrainMats` | `03-ui.js` | 2596 |
| `_returnOne` | `06-render.js` | 3185 |
| `_returnOneNow` | `06-render.js` | 3210 |
| `_setTrainFilter` | `03-ui.js` | 2628 |
| `_showTrainResult` | `03-ui.js` | 2832 |
| `_simulateStatGain` | `03-ui.js` | 2758 |
| `_srgbLin` | `01-data.js` | 644 |
| `_stadThumb` | `03-ui.js` | 3155 |
| `_stubDeckOf` | `api.js` | 161 |
| `_stubName` | `api.js` | 65 |
| `_stubPool` | `api.js` | 120 |
| `_stubRand` | `api.js` | 58 |
| `_stubRp` | `api.js` | 74 |
| `_stubTier` | `api.js` | 115 |
| `_trainCanAdd` | `03-ui.js` | 2461 |
| `_trainProjected` | `03-ui.js` | 2443 |
| `_trainQtyAdj` | `03-ui.js` | 2614 |
| `_trainRowTap` | `03-ui.js` | 2604 |
| `_trainSelectAll` | `03-ui.js` | 2466 |
| `_ucHealStuckCallup` | `03-ui.js` | 2423 |
| `_umBtn` | `04-engine.js` | 2198 |
| `_umRefresh` | `04-engine.js` | 2324 |
| `_umRow` | `04-engine.js` | 2193 |
| `abortBlob` | `00-preload.js` | 76 |
| `abs` | `00-preload.js` | 33 |
| `accumulateCareer` | `02-state.js` | 572 |
| `actAt` | `06-render.js` | 713 |
| `actAtAim` | `06-render.js` | 666 |
| `actClipKey` | `06-render.js` | 601 |
| `activeSets` | `01-data.js` | 684 |
| `actorKind` | `06-render.js` | 589 |
| `actorPackPose` | `06-render.js` | 809 |
| `actorStat` | `06-render.js` | 339 |
| `actWallMs` | `06-render.js` | 629 |
| `adCardHTML` | `16-flags.js` | 301 |
| `add` | `01-data.js` | 802 |
| `add` | `02-state.js` | 576 |
| `addComm` | `06-render.js` | 5883 |
| `addFlash` | `17-faceoff-fx.js` | 423 |
| `addToCollection` | `03-ui.js` | 1695 |
| `adjustDeckPoolHeight` | `03-ui.js` | 3784 |
| `advance` | `03-ui.js` | 2952 |
| `advanceRunnersOnOut` | `04-engine.js` | 150 |
| `advanceRunnersStep` | `06-render.js` | 4848 |
| `advanceRunPhase` | `06-render.js` | 772 |
| `aiBatterGuess` | `04-engine.js` | 2519 |
| `aiTactic` | `04-engine.js` | 1012 |
| `animateBatterAdvance` | `06-render.js` | 4639 |
| `animateBoxHeight` | `04-engine.js` | 1457 |
| `animateDoublePlay` | `06-render.js` | 3958 |
| `animateError` | `06-render.js` | 4466 |
| `animateFlyOut` | `06-render.js` | 4126 |
| `animateGroundOut` | `06-render.js` | 3705 |
| `animateHBPBeat` | `06-render.js` | 3618 |
| `animateHBPPitch` | `05-playback.js` | 228 |
| `animateHit` | `06-render.js` | 4957 |
| `animateNumber` | `03-ui.js` | 338 |
| `animatePackPitch` | `06-render.js` | 3435 |
| `animatePitch` | `06-render.js` | 3627 |
| `animatePitchLight` | `05-playback.js` | 220 |
| `animateRunnersAfterHit` | `06-render.js` | 4674 |
| `animateSteal` | `06-render.js` | 5291 |
| `animateStealCaught` | `06-render.js` | 5366 |
| `animateStrikeout` | `06-render.js` | 3628 |
| `animateStrikeThrowOut` | `06-render.js` | 5341 |
| `animateWalk` | `06-render.js` | 5423 |
| `animateWildThrow` | `06-render.js` | 4879 |
| `apply` | `00-layout-width.js` | 49 |
| `applyColumnHeights` | `04-engine.js` | 1370 |
| `applyDemoFixture` | `03-ui.js` | 12 |
| `applyDpRunnerPlays` | `04-engine.js` | 133 |
| `applyFielderRunnerShift` | `06-render.js` | 3267 |
| `applyFieldGeometry` | `06-render.js` | 201 |
| `applyFloat` | `06-render.js` | 2262 |
| `applyGachaResult` | `03-ui.js` | 3666 |
| `applyHit` | `04-engine.js` | 61 |
| `applyKeyVisualSet` | `03-ui.js` | 864 |
| `applyProfile` | `02-state.js` | 320 |
| `applySetToCard` | `01-data.js` | 730 |
| `applySetToDeck` | `01-data.js` | 750 |
| `applySpecial` | `06-render.js` | 2247 |
| `applyStadiumConfig` | `06-render.js` | 106 |
| `applyTacticFold` | `04-engine.js` | 1988 |
| `applyTacticFoldInner` | `04-engine.js` | 1997 |
| `applyTierBonus` | `01-data.js` | 637 |
| `applyTierClass` | `03-ui.js` | 508 |
| `applyUserZoom` | `06-render.js` | 1153 |
| `armLayoutScaleComp` | `06-render.js` | 1257 |
| `armResultComm` | `06-render.js` | 3700 |
| `arp` | `09-bgm.js` | 707 |
| `at` | `03-ui.js` | 3031 |
| `at` | `07-main.js` | 152 |
| `at` | `07-main.js` | 260 |
| `at` | `17-faceoff-fx.js` | 135 |
| `at` | `api.js` | 204 |
| `availBullpen` | `04-engine.js` | 1183 |
| `avatarById` | `01-data.js` | 1048 |
| `avatarNodeHTML` | `03-ui.js` | 1984 |
| `avg` | `02-state.js` | 666 |
| `avg` | `12-leaderboard.js` | 576 |
| `awaitBallHome` | `06-render.js` | 4752 |
| `awaitCatcherHome` | `06-render.js` | 1346 |
| `awaitOutfieldReturn` | `06-render.js` | 3080 |
| `axis` | `17-faceoff-fx.js` | 320 |
| `bad` | `14-mailbox.js` | 55 |
| `bakeField` | `06-render.js` | 1225 |
| `bakeSprites` | `06-render.js` | 584 |
| `ballArc` | `06-render.js` | 2387 |
| `ballHolderId` | `06-render.js` | 4729 |
| `ballHomeTargetId` | `06-render.js` | 4794 |
| `bandOf` | `17-faceoff-fx.js` | 300 |
| `base` | `06-maps.js` | 23 |
| `base` | `12-leaderboard.js` | 512 |
| `batterTable` | `02-state.js` | 491 |
| `bell` | `09-bgm.js` | 584 |
| `benchBanner` | `04-engine.js` | 727 |
| `benchClearApply` | `04-engine.js` | 901 |
| `benchClearFight` | `04-engine.js` | 890 |
| `benchClearMinigame` | `04-engine.js` | 737 |
| `benchClearRoll` | `04-engine.js` | 884 |
| `benchClearWarning` | `04-engine.js` | 822 |
| `bestBlockHTML` | `02-state.js` | 751 |
| `beyondM` | `06-render.js` | 301 |
| `bgmBack` | `03-ui.js` | 2903 |
| `bgUrls` | `00-preload.js` | 151 |
| `bind` | `03-ui.js` | 1192 |
| `bindChipEdgeFade` | `03-ui.js` | 4596 |
| `bindFrames` | `08-audio.js` | 560 |
| `bindLiveScoreboard` | `07-main.js` | 319 |
| `bindZoomGestures` | `06-render.js` | 1187 |
| `bitmap` | `06-maps.js` | 42 |
| `blankBatter` | `02-state.js` | 125 |
| `blankPitcher` | `02-state.js` | 126 |
| `blinkOutActor` | `06-render.js` | 5521 |
| `blocked` | `00-preload.js` | 37 |
| `boot` | `00-layout-width.js` | 92 |
| `boot` | `08-audio.js` | 572 |
| `boot` | `10-gate.js` | 254 |
| `bounceZ` | `06-render.js` | 2380 |
| `bounds` | `06-maps.js` | 231 |
| `boxFindBatter` | `02-state.js` | 128 |
| `boxFindPitcher` | `02-state.js` | 129 |
| `boxXY` | `06-render.js` | 2467 |
| `brass` | `08-audio.js` | 86 |
| `brass` | `09-bgm.js` | 169 |
| `breathe` | `17-faceoff-fx.js` | 275 |
| `build` | `02-state.js` | 183 |
| `buildDOM` | `16-flags.js` | 150 |
| `buildGate` | `10-gate.js` | 73 |
| `buildLayer` | `06-maps.js` | 153 |
| `buildLineScoreHTML` | `02-state.js` | 511 |
| `buildNoteGridHTML` | `02-state.js` | 517 |
| `buildPackTimelines` | `06-render.js` | 483 |
| `buildPitchSeq` | `05-playback.js` | 203 |
| `buildPosSprites` | `03-ui.js` | 3454 |
| `buildShopBodyHTML` | `03-ui.js` | 3221 |
| `buildSummaryHTML` | `02-state.js` | 910 |
| `buildVerdict` | `02-state.js` | 885 |
| `burst` | `17-faceoff-fx.js` | 250 |
| `burstSparks` | `06-render.js` | 2095 |
| `busFor` | `09-bgm.js` | 159 |
| `buyAdCard` | `03-ui.js` | 3278 |
| `buyDeckSlot` | `03-ui.js` | 3306 |
| `buyStadium` | `03-ui.js` | 3363 |
| `buzz` | `08-audio.js` | 490 |
| `C9Load` | `00-preload.js` | 20 |
| `C9Maps` | `06-maps.js` | 19 |
| `call` | `api.js` | 593 |
| `callupCapRank` | `02-state.js` | 1039 |
| `callupFxBand` | `03-ui.js` | 2883 |
| `callupLocked` | `02-state.js` | 1051 |
| `callupRemaining` | `02-state.js` | 1045 |
| `camFollowBall` | `06-render.js` | 1379 |
| `camIdlePoint` | `06-render.js` | 1303 |
| `camLegacy` | `06-render.js` | 1241 |
| `camSettleIdle` | `06-render.js` | 1327 |
| `camToActor` | `06-render.js` | 1286 |
| `camToIdle` | `06-render.js` | 1359 |
| `cancelAnims` | `17-faceoff-fx.js` | 137 |
| `canPanView` | `06-render.js` | 1140 |
| `capFoulDepth` | `06-render.js` | 1015 |
| `cardBodyStyle` | `01-data.js` | 204 |
| `cardCanCallup` | `02-state.js` | 1084 |
| `cardHTML` | `03-ui.js` | 3496 |
| `cardIdByName` | `02-state.js` | 556 |
| `cardIds` | `00-preload.js` | 228 |
| `cardSig` | `00-preload.js` | 233 |
| `cardSprite` | `03-ui.js` | 3473 |
| `cardSpriteImg` | `03-ui.js` | 3485 |
| `cardStatCapped` | `02-state.js` | 1078 |
| `cardState` | `02-state.js` | 1060 |
| `cardStatKeys` | `02-state.js` | 1076 |
| `cardUpSteps` | `02-state.js` | 1043 |
| `cardUrls` | `00-preload.js` | 236 |
| `careerBlankBat` | `02-state.js` | 552 |
| `careerBlankPit` | `02-state.js` | 553 |
| `careerEntry` | `02-state.js` | 562 |
| `careerLeadersHTML` | `02-state.js` | 771 |
| `careerTeamHTML` | `02-state.js` | 687 |
| `cell` | `02-state.js` | 690 |
| `cell` | `02-state.js` | 738 |
| `cell` | `07-main.js` | 299 |
| `changeDeckSort` | `03-ui.js` | 3760 |
| `chip` | `03-ui.js` | 3133 |
| `chip` | `03-ui.js` | 4621 |
| `chipRect` | `06-render.js` | 1697 |
| `choice` | `02-state.js` | 80 |
| `chooseDesign` | `16-flags.js` | 139 |
| `choosePitch` | `04-engine.js` | 1128 |
| `choosePitchGuess` | `04-engine.js` | 2053 |
| `chooseTactic` | `04-engine.js` | 1065 |
| `chordTones` | `09-bgm.js` | 51 |
| `claimFxBox` | `03-ui.js` | 1480 |
| `claimFxTarget` | `03-ui.js` | 1471 |
| `claimSeasonMission` | `13-season.js` | 261 |
| `claimWeekly` | `03-ui.js` | 1402 |
| `clamp` | `17-faceoff-fx.js` | 34 |
| `clampCommentary` | `04-engine.js` | 1854 |
| `clampToField` | `06-render.js` | 1028 |
| `clampToIdleView` | `06-render.js` | 3015 |
| `clampToPlayable` | `06-render.js` | 1080 |
| `clap` | `09-bgm.js` | 270 |
| `clash` | `17-faceoff-fx.js` | 224 |
| `cleanup` | `03-ui.js` | 3997 |
| `clearRunners` | `06-render.js` | 3151 |
| `clearRunnersGraceful` | `06-render.js` | 3159 |
| `clearSeq` | `03-ui.js` | 2901 |
| `clipBodyScale` | `06-render.js` | 445 |
| `clipMinMs` | `06-render.js` | 560 |
| `clipPath` | `16-flags.js` | 199 |
| `clipPhaseEndFrac` | `06-render.js` | 2508 |
| `clipRegX` | `06-render.js` | 444 |
| `cloneCard` | `05-playback.js` | 22 |
| `cloneDeckShape` | `03-ui.js` | 3770 |
| `close` | `03-ui.js` | 2687 |
| `close` | `07-main.js` | 314 |
| `closeCardDetail` | `03-ui.js` | 2412 |
| `closeCardTrainModal` | `03-ui.js` | 2224 |
| `closeDeckSortMenu` | `03-ui.js` | 3761 |
| `closeLbNotice` | `03-ui.js` | 308 |
| `closeMlogTip` | `01-data.js` | 187 |
| `closeModalFx` | `03-ui.js` | 2400 |
| `closeOptionSheet` | `03-ui.js` | 2651 |
| `closeProfile` | `03-ui.js` | 1961 |
| `closeRecordDetail` | `02-state.js` | 456 |
| `closeRewardModal` | `03-ui.js` | 1593 |
| `closeSeason` | `02-state.js` | 641 |
| `closeSettings` | `03-ui.js` | 1921 |
| `closeStadiumPreview` | `03-ui.js` | 3202 |
| `closeSubMenu` | `04-engine.js` | 2038 |
| `closeTeamInfo` | `03-ui.js` | 2209 |
| `closeTicketBuy` | `03-ui.js` | 1294 |
| `closeTierInfo` | `03-ui.js` | 2155 |
| `closeTrainingModal` | `03-ui.js` | 2749 |
| `closeUserDeck` | `12-leaderboard.js` | 484 |
| `closeUserMaster` | `04-engine.js` | 2191 |
| `clr` | `03-ui.js` | 4337 |
| `cmpKey` | `02-state.js` | 882 |
| `coarse` | `00-preload.js` | 30 |
| `coinFloat` | `03-ui.js` | 363 |
| `colEntry` | `02-state.js` | 1042 |
| `colTabButtons` | `03-ui.js` | 1719 |
| `colTabByKey` | `03-ui.js` | 1720 |
| `commonNavMarkup` | `02-state.js` | 89 |
| `computePlateLift` | `06-render.js` | 2081 |
| `confettiBurst` | `07-main.js` | 387 |
| `confirmResetSave` | `03-ui.js` | 1931 |
| `confirmSub` | `04-engine.js` | 2026 |
| `coreTiles` | `06-maps.js` | 171 |
| `countBuildup` | `05-playback.js` | 292 |
| `countUp` | `03-ui.js` | 2916 |
| `courseChip` | `01-data.js` | 143 |
| `coverBase` | `06-render.js` | 2692 |
| `cropTex` | `17-faceoff-fx.js` | 301 |
| `crowd` | `08-audio.js` | 225 |
| `cssUrl` | `17-faceoff-fx.js` | 48 |
| `cssUrls` | `00-preload.js` | 169 |
| `cueVoice` | `09-bgm.js` | 744 |
| `currentBasesOuts` | `04-engine.js` | 2166 |
| `currentScreen` | `02-state.js` | 967 |
| `currentStreak` | `02-state.js` | 633 |
| `cwGetUserHeight` | `04-engine.js` | 1846 |
| `cwLineHeight` | `04-engine.js` | 1357 |
| `cwSetUserHeight` | `04-engine.js` | 1834 |
| `cwSetUserHeightInner` | `04-engine.js` | 1838 |
| `cymSwell` | `09-bgm.js` | 670 |
| `dBall` | `04-engine.js` | 781 |
| `dCap` | `04-engine.js` | 782 |
| `dead` | `06-maps.js` | 34 |
| `decide` | `03-ui.js` | 957 |
| `decideFinalCount` | `05-playback.js` | 186 |
| `deckBundleWheel` | `03-ui.js` | 4070 |
| `deckCardFits` | `03-ui.js` | 3978 |
| `deckCardId` | `03-ui.js` | 3817 |
| `deckCardList` | `01-data.js` | 764 |
| `deckFitBoard` | `03-ui.js` | 3799 |
| `deckFxClear` | `03-ui.js` | 4081 |
| `deckFxData` | `03-ui.js` | 4161 |
| `deckFxReduce` | `03-ui.js` | 3877 |
| `deckFxStatGroups` | `03-ui.js` | 4189 |
| `deckIsComplete` | `03-ui.js` | 3830 |
| `deckMarkSaved` | `03-ui.js` | 3897 |
| `deckPoolFx` | `03-ui.js` | 4084 |
| `deckRevealPool` | `03-ui.js` | 4488 |
| `deckRevealTray` | `03-ui.js` | 3965 |
| `deckSaveState` | `03-ui.js` | 3898 |
| `deckSig` | `03-ui.js` | 3895 |
| `deckSlotCardId` | `03-ui.js` | 3922 |
| `deckSlotChip` | `03-ui.js` | 4517 |
| `deckSlotFx` | `03-ui.js` | 3878 |
| `deckSlotKey` | `03-ui.js` | 3977 |
| `deckSlotList` | `03-ui.js` | 3832 |
| `deckSnapSigs` | `03-ui.js` | 3896 |
| `deckTrayCards` | `03-ui.js` | 3925 |
| `deckTrayClose` | `03-ui.js` | 3924 |
| `deckTrayControls` | `03-ui.js` | 3950 |
| `deckTrayDrop` | `03-ui.js` | 3976 |
| `deckTrayEdgeScroll` | `03-ui.js` | 3981 |
| `deckTrayInput` | `03-ui.js` | 3988 |
| `deckTrayMode` | `03-ui.js` | 3917 |
| `deckTrayOpen` | `03-ui.js` | 3918 |
| `deckTrayRender` | `03-ui.js` | 3926 |
| `deckTraySync` | `03-ui.js` | 3923 |
| `deckTrayTap` | `03-ui.js` | 3975 |
| `deckUsedIds` | `03-ui.js` | 3829 |
| `deriveFielders` | `06-render.js` | 155 |
| `dGlove` | `04-engine.js` | 783 |
| `dirOf` | `06-render.js` | 2429 |
| `doCardTraining` | `03-ui.js` | 2336 |
| `doGacha` | `03-ui.js` | 3646 |
| `done` | `04-engine.js` | 1119 |
| `done` | `04-engine.js` | 1150 |
| `done` | `04-engine.js` | 1475 |
| `done` | `04-engine.js` | 2069 |
| `done` | `06-maps.js` | 43 |
| `doSubstitute` | `04-engine.js` | 1190 |
| `doTraining` | `03-ui.js` | 2770 |
| `drainScoreFlash` | `06-render.js` | 5496 |
| `draw` | `06-maps.js` | 241 |
| `draw` | `16-flags.js` | 224 |
| `drawBall` | `06-render.js` | 1751 |
| `drawBanner` | `06-render.js` | 2036 |
| `drawBat` | `06-render.js` | 1740 |
| `drawFloats` | `06-render.js` | 2128 |
| `drawFullCount` | `06-render.js` | 2003 |
| `drawFx` | `06-render.js` | 1948 |
| `drawGlow` | `17-faceoff-fx.js` | 356 |
| `drawLabel` | `06-render.js` | 1679 |
| `drawMotes` | `17-faceoff-fx.js` | 390 |
| `drawnRect` | `17-faceoff-fx.js` | 395 |
| `drawParts` | `17-faceoff-fx.js` | 380 |
| `drawPole` | `16-flags.js` | 205 |
| `drawScene` | `06-render.js` | 1773 |
| `drawSeam` | `16-flags.js` | 215 |
| `drawShadow` | `06-render.js` | 1663 |
| `drawSlideDust` | `06-render.js` | 882 |
| `drawSparks` | `06-render.js` | 2099 |
| `drawSprite` | `06-render.js` | 906 |
| `drawStream` | `17-faceoff-fx.js` | 327 |
| `drop` | `00-preload.js` | 135 |
| `drop` | `06-maps.js` | 40 |
| `dropAll` | `00-preload.js` | 145 |
| `dropOpening` | `00-preload.js` | 258 |
| `drum` | `09-bgm.js` | 310 |
| `drum2` | `08-audio.js` | 217 |
| `drumHit` | `08-audio.js` | 221 |
| `dust` | `17-faceoff-fx.js` | 432 |
| `ease` | `07-main.js` | 188 |
| `ease` | `16-flags.js` | 118 |
| `easeIn` | `06-render.js` | 2316 |
| `easeIO` | `06-render.js` | 2314 |
| `easeLinear` | `06-render.js` | 2318 |
| `easeOut` | `06-render.js` | 2315 |
| `easeStart` | `06-render.js` | 2326 |
| `echo` | `03-ui.js` | 2958 |
| `edge` | `03-ui.js` | 4009 |
| `eff` | `03-ui.js` | 2167 |
| `effectiveViewZoom` | `06-render.js` | 1126 |
| `el` | `17-faceoff-fx.js` | 36 |
| `emptyState` | `03-ui.js` | 401 |
| `end` | `03-ui.js` | 211 |
| `endResolve` | `04-engine.js` | 633 |
| `ensure` | `08-audio.js` | 31 |
| `ensure` | `09-bgm.js` | 92 |
| `ensure` | `11-devtools.js` | 23 |
| `ensure` | `17-faceoff-fx.js` | 105 |
| `ensureCareer` | `02-state.js` | 529 |
| `ensureCommonNavs` | `02-state.js` | 103 |
| `ensureDeckSystem` | `03-ui.js` | 3771 |
| `ensureRepertoire` | `01-data.js` | 816 |
| `ensureWorld` | `06-maps.js` | 114 |
| `entrance` | `17-faceoff-fx.js` | 181 |
| `entry` | `00-preload.js` | 100 |
| `equipStadiumFromShop` | `03-ui.js` | 3378 |
| `era` | `02-state.js` | 667 |
| `errorFielderPool` | `06-render.js` | 4462 |
| `errorFloat` | `06-render.js` | 2217 |
| `errorGrade` | `06-render.js` | 4453 |
| `esc` | `03-ui.js` | 2660 |
| `evalSp` | `04-engine.js` | 351 |
| `evalSpecialLive` | `04-engine.js` | 560 |
| `evRuns` | `04-engine.js` | 349 |
| `f` | `01-data.js` | 766 |
| `f` | `17-faceoff-fx.js` | 85 |
| `faceActor` | `06-render.js` | 2439 |
| `faceGuard` | `17-faceoff-fx.js` | 402 |
| `faceIdle` | `06-render.js` | 2435 |
| `faceoffFacing` | `15-faceoff.js` | 98 |
| `faceoffFitTitle` | `15-faceoff.js` | 174 |
| `FaceoffFX` | `17-faceoff-fx.js` | 31 |
| `faceoffPortraitSrc` | `15-faceoff.js` | 88 |
| `faceoffRoster` | `15-faceoff.js` | 143 |
| `faceoffStart` | `15-faceoff.js` | 193 |
| `faceoffTeamHTML` | `15-faceoff.js` | 155 |
| `faceoffWarm` | `17-faceoff-fx.js` | 541 |
| `faceoffZOrder` | `15-faceoff.js` | 130 |
| `fadeBus` | `09-bgm.js` | 146 |
| `fail` | `00-preload.js` | 84 |
| `fail` | `api.js` | 39 |
| `failSafe` | `16-flags.js` | 255 |
| `fairWindow` | `06-render.js` | 1009 |
| `fast` | `16-flags.js` | 319 |
| `fenceFitFieldH` | `06-render.js` | 5904 |
| `fenceMinFieldH` | `06-render.js` | 5931 |
| `fencePt` | `06-render.js` | 990 |
| `fenceR` | `06-render.js` | 986 |
| `fetchBallIfLoose` | `06-render.js` | 4767 |
| `field` | `04-engine.js` | 639 |
| `fieldBounds` | `06-render.js` | 5955 |
| `fieldBufPrealloc` | `06-render.js` | 1447 |
| `fielderRole` | `06-render.js` | 340 |
| `fieldMetres` | `06-render.js` | 296 |
| `fieldMinPx` | `04-engine.js` | 1318 |
| `fileSrc` | `09-bgm.js` | 1071 |
| `fillFinalScoreboard` | `05-playback.js` | 342 |
| `fillKeepFor` | `06-render.js` | 2830 |
| `fillUntilRunners` | `06-render.js` | 2961 |
| `filterCol` | `03-ui.js` | 3072 |
| `filterColTeam` | `03-ui.js` | 3123 |
| `filterDeckPoolTeam` | `03-ui.js` | 4642 |
| `findCard` | `02-state.js` | 1088 |
| `finish` | `00-preload.js` | 89 |
| `finish` | `03-ui.js` | 2927 |
| `finish` | `03-ui.js` | 3631 |
| `finish` | `04-engine.js` | 769 |
| `finish` | `07-main.js` | 171 |
| `finish` | `07-main.js` | 269 |
| `finish` | `17-faceoff-fx.js` | 157 |
| `first` | `16-flags.js` | 143 |
| `firstReady` | `10-gate.js` | 224 |
| `fit` | `16-flags.js` | 315 |
| `fitGameColumn` | `04-engine.js` | 1855 |
| `fitQuick` | `03-ui.js` | 841 |
| `fitStage` | `03-ui.js` | 974 |
| `fix` | `02-state.js` | 238 |
| `fixDeck` | `02-state.js` | 253 |
| `fixDeck` | `02-state.js` | 271 |
| `flagImgs` | `16-flags.js` | 126 |
| `flagMode` | `16-flags.js` | 28 |
| `flagPose` | `16-flags.js` | 192 |
| `flagSolveLayout` | `16-flags.js` | 44 |
| `FlagWipe` | `16-flags.js` | 113 |
| `flashSum` | `17-faceoff-fx.js` | 422 |
| `floatText` | `06-render.js` | 2197 |
| `flushResultComm` | `06-render.js` | 3701 |
| `flushScoreFlash` | `06-render.js` | 5487 |
| `fmOf` | `16-flags.js` | 51 |
| `fmtAvg` | `02-state.js` | 668 |
| `fmtIP` | `02-state.js` | 160 |
| `fmtIP` | `02-state.js` | 669 |
| `fmtN` | `03-ui.js` | 2111 |
| `followHeldBall` | `06-render.js` | 2741 |
| `foot` | `15-faceoff.js` | 138 |
| `forScreen` | `09-bgm.js` | 1132 |
| `foulLineDeg` | `06-render.js` | 1076 |
| `fpt` | `06-render.js` | 985 |
| `FR` | `04-engine.js` | 632 |
| `frame` | `04-engine.js` | 645 |
| `frame` | `04-engine.js` | 785 |
| `frame` | `17-faceoff-fx.js` | 496 |
| `frameBody` | `17-faceoff-fx.js` | 502 |
| `freeLevels` | `06-maps.js` | 84 |
| `fresh` | `03-ui.js` | 4538 |
| `fumbleBeat` | `06-render.js` | 2782 |
| `fxAdInnerHTML` | `03-ui.js` | 4238 |
| `fxAdRowHTML` | `03-ui.js` | 4247 |
| `fxAllOpen` | `03-ui.js` | 4110 |
| `fxApplyOpen` | `03-ui.js` | 4118 |
| `fxDetailHTML` | `03-ui.js` | 4149 |
| `fxEnsureDetailSkeleton` | `03-ui.js` | 4362 |
| `fxEnsureSkeleton` | `03-ui.js` | 4350 |
| `fxForSpecial` | `06-render.js` | 2227 |
| `fxFullHTML` | `03-ui.js` | 4251 |
| `fxParkRowHTML` | `03-ui.js` | 4224 |
| `fxRand` | `17-faceoff-fx.js` | 28 |
| `fxSetInnerHTML` | `03-ui.js` | 4212 |
| `fxSetRowHTML` | `03-ui.js` | 4221 |
| `gachaMilestoneRate` | `01-data.js` | 948 |
| `gachaMilestoneRemain` | `01-data.js` | 955 |
| `gameConfirm` | `03-ui.js` | 3334 |
| `gameReady` | `17-faceoff-fx.js` | 72 |
| `gameSfx` | `06-render.js` | 3315 |
| `gameToast` | `03-ui.js` | 3350 |
| `gapOf` | `17-faceoff-fx.js` | 325 |
| `gateOpen` | `09-bgm.js` | 1084 |
| `generateAIDeck` | `03-ui.js` | 4812 |
| `genRepertoire` | `01-data.js` | 793 |
| `get` | `06-maps.js` | 39 |
| `getActiveDeck` | `03-ui.js` | 3772 |
| `getCourse` | `04-engine.js` | 477 |
| `getGuess` | `04-engine.js` | 478 |
| `getTempRunner` | `06-render.js` | 5256 |
| `getY` | `06-render.js` | 5971 |
| `go` | `10-gate.js` | 87 |
| `go` | `10-gate.js` | 164 |
| `go` | `16-flags.js` | 337 |
| `goColTeam` | `03-ui.js` | 3116 |
| `goScreen` | `02-state.js` | 977 |
| `grant` | `03-ui.js` | 1424 |
| `guard` | `api.js` | 43 |
| `gvFlash` | `03-ui.js` | 395 |
| `halt` | `17-faceoff-fx.js` | 174 |
| `halve` | `06-maps.js` | 63 |
| `handleSteal` | `04-engine.js` | 939 |
| `hbpImpact` | `06-render.js` | 3556 |
| `hideGate` | `10-gate.js` | 131 |
| `hideMoraleTip` | `04-engine.js` | 710 |
| `hitArc` | `06-render.js` | 2631 |
| `hitFlightMs` | `06-render.js` | 2628 |
| `hold` | `10-gate.js` | 59 |
| `holdBall` | `06-render.js` | 2719 |
| `host` | `00-layout-width.js` | 34 |
| `hz` | `09-bgm.js` | 40 |
| `idleZoom` | `06-render.js` | 363 |
| `img` | `00-preload.js` | 123 |
| `impact` | `08-audio.js` | 167 |
| `impact` | `09-bgm.js` | 599 |
| `impact` | `17-faceoff-fx.js` | 217 |
| `inFillKeepOut` | `06-render.js` | 2840 |
| `infoIcon` | `01-data.js` | 148 |
| `initCanvas` | `06-render.js` | 5820 |
| `initGL` | `16-flags.js` | 158 |
| `initLiveBox` | `02-state.js` | 127 |
| `invalidateShopCache` | `03-ui.js` | 3276 |
| `isData` | `00-preload.js` | 27 |
| `isPitcherSlot` | `03-ui.js` | 3815 |
| `isStar` | `17-faceoff-fx.js` | 180 |
| `jit` | `08-audio.js` | 165 |
| `josa` | `02-state.js` | 15 |
| `judge` | `04-engine.js` | 635 |
| `juggleBeat` | `06-render.js` | 2934 |
| `keyOf` | `00-preload.js` | 34 |
| `kick` | `00-layout-width.js` | 80 |
| `kick` | `03-ui.js` | 1194 |
| `kick` | `17-faceoff-fx.js` | 282 |
| `kill` | `03-ui.js` | 4296 |
| `knownCardId` | `02-state.js` | 236 |
| `kvBox` | `03-ui.js` | 881 |
| `kvInfo` | `03-ui.js` | 862 |
| `kvOptionHTML` | `03-ui.js` | 1224 |
| `kvPlLeft` | `03-ui.js` | 876 |
| `kvSet` | `03-ui.js` | 861 |
| `kvSetKey` | `03-ui.js` | 662 |
| `kvThumbStyle` | `03-ui.js` | 1216 |
| `laneOffsetToFoul` | `06-render.js` | 4593 |
| `late` | `00-preload.js` | 69 |
| `layoutGame` | `06-render.js` | 5960 |
| `layoutGameColumn` | `04-engine.js` | 1510 |
| `layoutScaleCompNow` | `06-render.js` | 1249 |
| `lbAddWeekly` | `12-leaderboard.js` | 89 |
| `lbAdjAvg` | `12-leaderboard.js` | 134 |
| `lbAdjEra` | `12-leaderboard.js` | 136 |
| `lbBestQualified` | `12-leaderboard.js` | 145 |
| `lbBestRateStat` | `12-leaderboard.js` | 165 |
| `lbClubHTML` | `12-leaderboard.js` | 423 |
| `lbClubScore` | `12-leaderboard.js` | 173 |
| `lbDaily` | `03-ui.js` | 561 |
| `lbdBack` | `02-state.js` | 976 |
| `lbDone` | `03-ui.js` | 613 |
| `lbDoneCount` | `03-ui.js` | 618 |
| `lbEvArm` | `03-ui.js` | 186 |
| `lbEvGo` | `03-ui.js` | 174 |
| `lbEvTap` | `03-ui.js` | 261 |
| `lbFootHTML` | `12-leaderboard.js` | 454 |
| `lbFormat` | `12-leaderboard.js` | 179 |
| `lbHeadHTML` | `12-leaderboard.js` | 350 |
| `lbHeroPress` | `03-ui.js` | 322 |
| `lbHigherIsBetter` | `12-leaderboard.js` | 188 |
| `lbInfoHTML` | `12-leaderboard.js` | 318 |
| `lbIsCumulative` | `12-leaderboard.js` | 186 |
| `lbMyClub` | `12-leaderboard.js` | 98 |
| `lbMyValue` | `12-leaderboard.js` | 109 |
| `lbNoticeBody` | `03-ui.js` | 254 |
| `lbPlayEnter` | `12-leaderboard.js` | 233 |
| `lbQualifyInn` | `12-leaderboard.js` | 131 |
| `lbQualifyOuts` | `12-leaderboard.js` | 130 |
| `lbQualifyPA` | `12-leaderboard.js` | 129 |
| `lbQuick` | `03-ui.js` | 90 |
| `lbRankHTML` | `12-leaderboard.js` | 395 |
| `lbResetRemainText` | `03-ui.js` | 550 |
| `lbSetClub` | `12-leaderboard.js` | 99 |
| `lbTeamGames` | `12-leaderboard.js` | 128 |
| `lbTilePress` | `03-ui.js` | 76 |
| `lbToday` | `03-ui.js` | 544 |
| `lbWeekKey` | `12-leaderboard.js` | 73 |
| `lbWeekly` | `03-ui.js` | 577 |
| `lbWeeklyBucket` | `12-leaderboard.js` | 83 |
| `leadOffRunners` | `06-render.js` | 3356 |
| `leadRunnerPoint` | `06-render.js` | 2847 |
| `level` | `06-maps.js` | 74 |
| `line` | `02-state.js` | 475 |
| `line` | `16-flags.js` | 220 |
| `list` | `03-ui.js` | 2680 |
| `list` | `03-ui.js` | 3995 |
| `liveNow` | `04-engine.js` | 2493 |
| `load` | `06-maps.js` | 176 |
| `loadGame` | `02-state.js` | 359 |
| `loadHistory` | `02-state.js` | 406 |
| `loadImg` | `16-flags.js` | 120 |
| `loadImg` | `17-faceoff-fx.js` | 42 |
| `loadTile` | `06-maps.js` | 139 |
| `lobbyAdTicket` | `03-ui.js` | 1267 |
| `lobbyClaimDaily` | `03-ui.js` | 1370 |
| `lobbyFocusMission` | `03-ui.js` | 1322 |
| `lobbyIdle` | `00-preload.js` | 201 |
| `lobbyRecords` | `03-ui.js` | 1318 |
| `lobbyVisible` | `03-ui.js` | 676 |
| `lockTacticPanel` | `04-engine.js` | 1980 |
| `loop` | `06-render.js` | 2280 |
| `loop` | `17-faceoff-fx.js` | 495 |
| `lost` | `06-maps.js` | 92 |
| `lowBalls` | `05-playback.js` | 191 |
| `lungeGameMs` | `06-render.js` | 660 |
| `lungeIntoDive` | `06-render.js` | 681 |
| `mailAttachText` | `14-mailbox.js` | 110 |
| `mailEsc` | `14-mailbox.js` | 87 |
| `mailExpireText` | `14-mailbox.js` | 100 |
| `mailNow` | `14-mailbox.js` | 88 |
| `mailRelDate` | `14-mailbox.js` | 89 |
| `mailValidate` | `14-mailbox.js` | 54 |
| `makeRemoteBackend` | `api.js` | 590 |
| `makeSampleRecord` | `02-state.js` | 213 |
| `makeSet` | `06-maps.js` | 99 |
| `manualViewZoom` | `06-render.js` | 1131 |
| `many` | `00-preload.js` | 124 |
| `markOut` | `06-render.js` | 4035 |
| `markSave` | `02-state.js` | 319 |
| `masterArm` | `04-engine.js` | 2459 |
| `masterDisarm` | `04-engine.js` | 2466 |
| `masterFeasible` | `04-engine.js` | 2111 |
| `masterTake` | `04-engine.js` | 2129 |
| `masterTerm` | `04-engine.js` | 2140 |
| `masterWhy` | `04-engine.js` | 2455 |
| `matchupLogHTML` | `01-data.js` | 142 |
| `maybeAISub` | `04-engine.js` | 2041 |
| `measure` | `17-faceoff-fx.js` | 121 |
| `melodyFor` | `09-bgm.js` | 952 |
| `metresBetween` | `06-render.js` | 297 |
| `mgDrawFrame` | `04-engine.js` | 583 |
| `migId` | `02-state.js` | 231 |
| `migrateProfileToV111` | `02-state.js` | 268 |
| `migrateRecordNames` | `02-state.js` | 189 |
| `missionDailyHTML` | `03-ui.js` | 1638 |
| `missionSeasonHTML` | `13-season.js` | 221 |
| `missionWeeklyHTML` | `03-ui.js` | 1665 |
| `mkHalf` | `06-maps.js` | 68 |
| `mkItem` | `04-engine.js` | 780 |
| `moraleAtkBuff` | `04-engine.js` | 694 |
| `moraleDefBuff` | `04-engine.js` | 695 |
| `moveActor` | `06-render.js` | 2541 |
| `mvpBatterScore` | `02-state.js` | 844 |
| `mvpPitcherScore` | `02-state.js` | 849 |
| `myHR` | `02-state.js` | 888 |
| `myK` | `02-state.js` | 889 |
| `nameOf` | `02-state.js` | 182 |
| `nameOf` | `02-state.js` | 777 |
| `navVisibleFor` | `02-state.js` | 115 |
| `nearestFielder` | `06-render.js` | 4710 |
| `newBus` | `09-bgm.js` | 140 |
| `newMote` | `17-faceoff-fx.js` | 385 |
| `newPart` | `17-faceoff-fx.js` | 370 |
| `nextTier` | `01-data.js` | 79 |
| `noise` | `08-audio.js` | 136 |
| `note` | `00-preload.js` | 29 |
| `note` | `06-maps.js` | 30 |
| `now` | `00-preload.js` | 31 |
| `now` | `06-maps.js` | 22 |
| `occXY` | `06-render.js` | 3259 |
| `off` | `06-render.js` | 1350 |
| `ok` | `16-flags.js` | 367 |
| `ok` | `api.js` | 38 |
| `on` | `08-audio.js` | 82 |
| `on` | `09-bgm.js` | 39 |
| `onClick` | `03-ui.js` | 2959 |
| `onDown` | `06-render.js` | 5972 |
| `onErr` | `00-preload.js` | 83 |
| `onk` | `10-gate.js` | 90 |
| `onKey` | `03-ui.js` | 2701 |
| `onKey` | `03-ui.js` | 2961 |
| `onKey` | `04-engine.js` | 638 |
| `onKey` | `04-engine.js` | 779 |
| `onLoad` | `00-preload.js` | 78 |
| `onMove` | `06-render.js` | 5978 |
| `onSkip` | `03-ui.js` | 2960 |
| `onTap` | `04-engine.js` | 636 |
| `onTap` | `04-engine.js` | 771 |
| `onTap` | `07-main.js` | 180 |
| `onTap` | `07-main.js` | 275 |
| `onUp` | `06-render.js` | 5986 |
| `open` | `16-flags.js` | 329 |
| `openCardDetail` | `03-ui.js` | 1739 |
| `openCol` | `03-ui.js` | 1703 |
| `openDeck` | `03-ui.js` | 3783 |
| `openDeckSlotShop` | `03-ui.js` | 3774 |
| `openDeckSortMenu` | `03-ui.js` | 3762 |
| `openingQueue` | `10-gate.js` | 24 |
| `openLbNotice` | `03-ui.js` | 271 |
| `openLeaderboard` | `12-leaderboard.js` | 200 |
| `openLeaderboardAtMe` | `12-leaderboard.js` | 292 |
| `openLiveScoreboard` | `07-main.js` | 294 |
| `openMailbox` | `14-mailbox.js` | 268 |
| `openMission` | `03-ui.js` | 1604 |
| `openOptionSheet` | `03-ui.js` | 2657 |
| `openProfile` | `03-ui.js` | 1947 |
| `openRecordDetail` | `02-state.js` | 466 |
| `openRecords` | `02-state.js` | 438 |
| `openRewardModal` | `03-ui.js` | 1572 |
| `openSettings` | `03-ui.js` | 1885 |
| `openSettingsLegacy` | `03-ui.js` | 1886 |
| `openShop` | `03-ui.js` | 3205 |
| `openStadiumPreview` | `03-ui.js` | 3160 |
| `openSubMenu` | `04-engine.js` | 2016 |
| `openTeamInfo` | `03-ui.js` | 2159 |
| `openTicketBuy` | `03-ui.js` | 1272 |
| `openTierInfo` | `03-ui.js` | 2092 |
| `openTrainingFor` | `03-ui.js` | 2217 |
| `openTrainingForUC` | `03-ui.js` | 2434 |
| `openUserDeck` | `12-leaderboard.js` | 466 |
| `oppBatterInfoHTML` | `01-data.js` | 134 |
| `oppPitcherInfoHTML` | `01-data.js` | 124 |
| `orderKids` | `03-ui.js` | 721 |
| `overThrowBeat` | `06-render.js` | 2917 |
| `overThrowTarget` | `06-render.js` | 2891 |
| `ownedTitles` | `01-data.js` | 1035 |
| `ownsStadium` | `03-ui.js` | 3153 |
| `p` | `17-faceoff-fx.js` | 362 |
| `p2` | `13-season.js` | 31 |
| `packClipFrame` | `06-render.js` | 561 |
| `packFrame` | `06-render.js` | 454 |
| `packTexture` | `06-render.js` | 455 |
| `padVoicing` | `09-bgm.js` | 59 |
| `paint` | `03-ui.js` | 4532 |
| `paintBase` | `06-maps.js` | 121 |
| `paintTile` | `06-maps.js` | 133 |
| `panLimits` | `06-render.js` | 1134 |
| `parkBadgeHTML` | `01-data.js` | 1005 |
| `parkFactor` | `01-data.js` | 1010 |
| `parkFactorOf` | `01-data.js` | 982 |
| `parkIsNeutral` | `01-data.js` | 983 |
| `parkPanelHTML` | `03-ui.js` | 3182 |
| `parkRows` | `01-data.js` | 990 |
| `parkSummary` | `01-data.js` | 999 |
| `parkTone` | `01-data.js` | 985 |
| `partway` | `06-render.js` | 4186 |
| `pbPress` | `17-faceoff-fx.js` | 281 |
| `persistHistory` | `02-state.js` | 405 |
| `phraseNotes` | `09-bgm.js` | 931 |
| `pick` | `03-ui.js` | 2695 |
| `pick` | `15-faceoff.js` | 144 |
| `pick` | `api.js` | 190 |
| `pickB` | `03-ui.js` | 4851 |
| `pickDesign` | `16-flags.js` | 119 |
| `pickFrom` | `03-ui.js` | 4834 |
| `pickMVP` | `02-state.js` | 856 |
| `pickoffMinigame` | `04-engine.js` | 600 |
| `pickP` | `03-ui.js` | 4855 |
| `pickPitch` | `01-data.js` | 826 |
| `pickTier` | `03-ui.js` | 4817 |
| `pitcherTable` | `02-state.js` | 493 |
| `pitchMps` | `06-render.js` | 336 |
| `pitchPlan` | `01-data.js` | 875 |
| `place` | `03-ui.js` | 4004 |
| `placeBallAtPlate` | `06-render.js` | 5275 |
| `placeKeyVisual` | `03-ui.js` | 887 |
| `placeWeekly` | `03-ui.js` | 731 |
| `plateFloatLift` | `06-render.js` | 2078 |
| `play` | `08-audio.js` | 499 |
| `play` | `17-faceoff-fx.js` | 151 |
| `playAct` | `06-render.js` | 705 |
| `playAtBatLive` | `04-engine.js` | 2468 |
| `playCallupFx` | `03-ui.js` | 2895 |
| `playClaimFx` | `03-ui.js` | 1529 |
| `playerCareerHTML` | `02-state.js` | 798 |
| `playErrorFx` | `06-render.js` | 1291 |
| `players` | `17-faceoff-fx.js` | 136 |
| `playEvent` | `06-render.js` | 5535 |
| `playGachaPreFx` | `03-ui.js` | 3599 |
| `playGame` | `05-playback.js` | 360 |
| `playGameEndFx` | `07-main.js` | 109 |
| `playHalfLive` | `04-engine.js` | 2780 |
| `playOnce` | `03-ui.js` | 683 |
| `playOnce` | `10-gate.js` | 155 |
| `playStealEvent` | `04-engine.js` | 979 |
| `playTabFx` | `03-ui.js` | 1710 |
| `playTierChangeFx` | `07-main.js` | 225 |
| `playTierUpFx` | `07-main.js` | 288 |
| `poll` | `10-gate.js` | 210 |
| `portraitSrc` | `01-portraits.js` | 87 |
| `ppClamp` | `04-engine.js` | 382 |
| `ppResolveContact` | `04-engine.js` | 405 |
| `ppResolvePitch` | `04-engine.js` | 384 |
| `ppRunAtBat` | `04-engine.js` | 414 |
| `prefetchMenus` | `00-preload.js` | 215 |
| `preload` | `17-faceoff-fx.js` | 82 |
| `preloadOpening` | `10-gate.js` | 247 |
| `preloadStadiums` | `06-render.js` | 98 |
| `prepare` | `17-faceoff-fx.js` | 140 |
| `prepStreams` | `17-faceoff-fx.js` | 314 |
| `prepTex` | `17-faceoff-fx.js` | 307 |
| `prerollDraw` | `17-faceoff-fx.js` | 480 |
| `prewarmShop` | `03-ui.js` | 3325 |
| `processSteal` | `04-engine.js` | 912 |
| `profileMainHTML` | `03-ui.js` | 1991 |
| `profileMasterHTML` | `03-ui.js` | 2086 |
| `profileSettingsHTML` | `03-ui.js` | 2054 |
| `profileTitleHTML` | `03-ui.js` | 2030 |
| `puff` | `04-engine.js` | 784 |
| `pump` | `00-preload.js` | 43 |
| `push` | `11-devtools.js` | 42 |
| `pushBatterGuess` | `04-engine.js` | 2517 |
| `pushPitch` | `05-playback.js` | 302 |
| `put` | `02-state.js` | 615 |
| `queueTacticSync` | `04-engine.js` | 1858 |
| `rand` | `02-state.js` | 79 |
| `rankApplyChallenger` | `07-main.js` | 360 |
| `rankApplyDelta` | `01-rank.js` | 101 |
| `rankBand` | `01-rank.js` | 74 |
| `rankBandIndex` | `01-rank.js` | 68 |
| `rankChallengerEligible` | `01-rank.js` | 143 |
| `rankChallengerQuota` | `01-rank.js` | 133 |
| `rankChallengerSet` | `01-rank.js` | 153 |
| `rankClaimFirstReward` | `07-main.js` | 375 |
| `rankDelta` | `01-rank.js` | 93 |
| `rankDemoteLine` | `01-rank.js` | 85 |
| `rankEntry` | `01-rank.js` | 84 |
| `rankInit` | `01-rank.js` | 219 |
| `rankInt` | `01-rank.js` | 65 |
| `rankIsActiveAccount` | `01-rank.js` | 139 |
| `rankMarkPlacement` | `01-rank.js` | 210 |
| `rankMatchEligible` | `01-rank.js` | 165 |
| `rankMatchSearch` | `01-rank.js` | 178 |
| `rankMigrateLegacy` | `01-rank.js` | 123 |
| `rankMyAccount` | `01-rank.js` | 283 |
| `rankNewlyAchieved` | `01-rank.js` | 270 |
| `rankNow` | `01-rank.js` | 195 |
| `rankOnGame` | `01-rank.js` | 261 |
| `rankResolveTier` | `01-rank.js` | 107 |
| `rankRewardToast` | `07-main.js` | 382 |
| `rankSeasonCarry` | `01-rank.js` | 117 |
| `rankSeasonCheck` | `01-rank.js` | 240 |
| `rankSeasonIdNow` | `01-rank.js` | 205 |
| `rankSeasonNo` | `01-rank.js` | 208 |
| `rankState` | `01-rank.js` | 196 |
| `rankTick` | `07-main.js` | 338 |
| `rankTierByPoints` | `01-rank.js` | 76 |
| `rankTierIndex` | `01-rank.js` | 78 |
| `rays` | `17-faceoff-fx.js` | 451 |
| `ready` | `00-preload.js` | 126 |
| `ready` | `06-maps.js` | 229 |
| `readyPoll` | `10-gate.js` | 235 |
| `recordDate` | `02-state.js` | 437 |
| `recordLiveAtBat` | `02-state.js` | 131 |
| `recordLiveSteal` | `02-state.js` | 130 |
| `recordNameMap` | `02-state.js` | 175 |
| `recordNamesKnown` | `02-state.js` | 419 |
| `recordPressFx` | `02-state.js` | 459 |
| `reduced` | `16-flags.js` | 117 |
| `reduced` | `17-faceoff-fx.js` | 35 |
| `reducedMotion` | `10-gate.js` | 21 |
| `refitField` | `06-render.js` | 99 |
| `refocus` | `03-ui.js` | 2681 |
| `refreshFieldMetric` | `06-render.js` | 283 |
| `refreshMapBounds` | `06-render.js` | 80 |
| `refreshRematchBtn` | `07-main.js` | 62 |
| `refreshTierRankBadge` | `03-ui.js` | 1252 |
| `refreshViewZoomBounds` | `06-render.js` | 1099 |
| `refreshWallet` | `03-ui.js` | 380 |
| `relayCutId` | `06-render.js` | 4802 |
| `release` | `06-maps.js` | 105 |
| `release` | `10-gate.js` | 111 |
| `releaseBall` | `06-render.js` | 2738 |
| `releaseBase` | `06-render.js` | 2990 |
| `rematchNow` | `07-main.js` | 79 |
| `removeFromDeck` | `03-ui.js` | 4523 |
| `render` | `03-ui.js` | 1066 |
| `render` | `04-engine.js` | 1153 |
| `renderBatterTables` | `02-state.js` | 492 |
| `renderBoxSummary` | `02-state.js` | 489 |
| `renderCareerSections` | `02-state.js` | 675 |
| `renderCol` | `03-ui.js` | 3418 |
| `renderColItems` | `03-ui.js` | 3392 |
| `renderColTeams` | `03-ui.js` | 3128 |
| `renderColTeamsTab` | `03-ui.js` | 3094 |
| `renderDeckSelector` | `03-ui.js` | 3773 |
| `renderDeckTeamChips` | `03-ui.js` | 4615 |
| `renderFaceoff` | `15-faceoff.js` | 201 |
| `renderGachaRates` | `03-ui.js` | 3534 |
| `renderHud` | `03-ui.js` | 1006 |
| `renderLeaderboard` | `12-leaderboard.js` | 244 |
| `renderLineScore` | `02-state.js` | 471 |
| `renderMasterPanel` | `04-engine.js` | 2427 |
| `renderMissionScreen` | `03-ui.js` | 1617 |
| `renderOffline` | `08-audio.js` | 509 |
| `renderPitcherTables` | `02-state.js` | 494 |
| `renderPostGameResult` | `02-state.js` | 944 |
| `renderProfileModal` | `03-ui.js` | 1968 |
| `renderRecordList` | `02-state.js` | 455 |
| `renderRecordsTierBadge` | `02-state.js` | 440 |
| `renderShopBody` | `03-ui.js` | 3267 |
| `renderShopCats` | `03-ui.js` | 3210 |
| `renderUserMasterInto` | `04-engine.js` | 2204 |
| `renderUserMasterPanel` | `04-engine.js` | 2209 |
| `renderWeeklyMini` | `03-ui.js` | 1328 |
| `repeatGacha` | `03-ui.js` | 3662 |
| `requeue` | `00-preload.js` | 95 |
| `resetCamera` | `06-render.js` | 1274 |
| `resetFieldVisual` | `06-render.js` | 3245 |
| `resetRunners` | `06-render.js` | 3144 |
| `resetSave` | `02-state.js` | 363 |
| `resetView` | `06-render.js` | 1178 |
| `resize` | `16-flags.js` | 181 |
| `restore` | `03-ui.js` | 1419 |
| `restore` | `10-gate.js` | 39 |
| `restoreColTab` | `03-ui.js` | 1725 |
| `retireBus` | `09-bgm.js` | 154 |
| `retryImg` | `00-preload.js` | 183 |
| `returnBallToPitcher` | `06-render.js` | 4813 |
| `returnFielders` | `06-render.js` | 3207 |
| `returnLeadRunners` | `06-render.js` | 3385 |
| `reveal` | `16-flags.js` | 340 |
| `rewardSparkHTML` | `03-ui.js` | 1553 |
| `ring` | `17-faceoff-fx.js` | 436 |
| `rnd` | `03-ui.js` | 144 |
| `rnd` | `17-faceoff-fx.js` | 33 |
| `rOf` | `06-render.js` | 226 |
| `rollErrorType` | `04-engine.js` | 23 |
| `rollGachaCard` | `03-ui.js` | 3573 |
| `rollGachaTier` | `03-ui.js` | 3556 |
| `rollSwell` | `09-bgm.js` | 712 |
| `row` | `02-state.js` | 471 |
| `row` | `02-state.js` | 514 |
| `row` | `02-state.js` | 807 |
| `row` | `03-ui.js` | 1891 |
| `row` | `03-ui.js` | 2058 |
| `row` | `03-ui.js` | 2980 |
| `row` | `07-main.js` | 302 |
| `run` | `03-ui.js` | 3652 |
| `runActor` | `06-render.js` | 2601 |
| `runBenchClearing` | `04-engine.js` | 868 |
| `runMatch` | `16-flags.js` | 358 |
| `runMps` | `06-render.js` | 332 |
| `safeClone` | `02-state.js` | 161 |
| `sampleNames` | `02-state.js` | 164 |
| `sanitizeCardRefs` | `02-state.js` | 237 |
| `saveDeck` | `03-ui.js` | 4669 |
| `saveGame` | `02-state.js` | 288 |
| `saveGameRecord` | `02-state.js` | 430 |
| `sc` | `01-data.js` | 831 |
| `scaleNote` | `09-bgm.js` | 46 |
| `scanBand` | `17-faceoff-fx.js` | 291 |
| `scatter` | `06-render.js` | 4902 |
| `schedule` | `09-bgm.js` | 987 |
| `scheduleTacticSync` | `04-engine.js` | 1863 |
| `scoreAtHome` | `06-render.js` | 5501 |
| `scoreFlash` | `04-engine.js` | 2760 |
| `scr` | `03-ui.js` | 3994 |
| `screenFlash` | `17-faceoff-fx.js` | 431 |
| `scrollChipIntoView` | `03-ui.js` | 4634 |
| `scrollLbToMe` | `12-leaderboard.js` | 276 |
| `seasonBlankStats` | `13-season.js` | 89 |
| `seasonBlockHTML` | `02-state.js` | 707 |
| `seasonBoundaryMs` | `13-season.js` | 95 |
| `seasonDefByNo` | `13-season.js` | 28 |
| `seasonDefs` | `13-season.js` | 42 |
| `seasonFmtDate` | `13-season.js` | 100 |
| `seasonNoAt` | `13-season.js` | 37 |
| `seasonStatRow` | `02-state.js` | 736 |
| `sectionOf` | `09-bgm.js` | 946 |
| `seedHistory` | `02-state.js` | 429 |
| `selectDeckForEdit` | `03-ui.js` | 3775 |
| `selectFromPool` | `03-ui.js` | 4648 |
| `set` | `02-state.js` | 438 |
| `set` | `02-state.js` | 470 |
| `set` | `02-state.js` | 946 |
| `set` | `04-engine.js` | 1254 |
| `set` | `06-render.js` | 3274 |
| `set` | `15-faceoff.js` | 205 |
| `setActivePool` | `03-ui.js` | 4544 |
| `setAvatar` | `03-ui.js` | 2023 |
| `setBall` | `06-render.js` | 2593 |
| `setColH` | `04-engine.js` | 1448 |
| `setColPad` | `04-engine.js` | 1419 |
| `setFeetBeat` | `06-render.js` | 2950 |
| `setFieldDefense` | `06-render.js` | 3098 |
| `setFirstTeamDeck` | `03-ui.js` | 3781 |
| `setKeyVisual` | `03-ui.js` | 1230 |
| `setLbScope` | `12-leaderboard.js` | 220 |
| `setMods` | `01-data.js` | 696 |
| `setNow` | `03-ui.js` | 1132 |
| `setRunnersToBases` | `06-render.js` | 3296 |
| `setSlotCard` | `03-ui.js` | 3823 |
| `setSpeed` | `05-playback.js` | 101 |
| `setStadium` | `06-render.js` | 100 |
| `setState` | `16-flags.js` | 286 |
| `setState` | `17-faceoff-fx.js` | 138 |
| `settings` | `08-audio.js` | 21 |
| `settings` | `09-bgm.js` | 31 |
| `setTitle` | `03-ui.js` | 2044 |
| `settle` | `03-ui.js` | 2937 |
| `settle` | `06-maps.js` | 48 |
| `settle` | `07-main.js` | 159 |
| `settle` | `07-main.js` | 263 |
| `setupFieldResize` | `06-render.js` | 5966 |
| `setupSprites` | `06-render.js` | 568 |
| `setUserZoom` | `06-render.js` | 1161 |
| `sfx` | `03-ui.js` | 2902 |
| `sh` | `16-flags.js` | 161 |
| `shaker` | `09-bgm.js` | 650 |
| `shard` | `17-faceoff-fx.js` | 458 |
| `shopCat` | `03-ui.js` | 3214 |
| `shopStateKey` | `03-ui.js` | 3204 |
| `shortHopBeat` | `06-render.js` | 2859 |
| `showAd` | `03-ui.js` | 4681 |
| `showCard` | `16-flags.js` | 311 |
| `showColItems` | `03-ui.js` | 3381 |
| `showColTeamsTab` | `03-ui.js` | 3084 |
| `showFaceoff` | `03-ui.js` | 4786 |
| `showGachaResult` | `03-ui.js` | 3693 |
| `showGameHud` | `04-engine.js` | 1213 |
| `showLockHint` | `09-bgm.js` | 1056 |
| `showMlogTip` | `01-data.js` | 166 |
| `showMoraleTip` | `04-engine.js` | 711 |
| `showResult` | `07-main.js` | 10 |
| `showTacticPanel` | `04-engine.js` | 1957 |
| `shy` | `06-render.js` | 3970 |
| `simulateAtBat` | `04-engine.js` | 26 |
| `simulateFullGame` | `04-engine.js` | 321 |
| `simulateHalfInning` | `04-engine.js` | 180 |
| `simulateOneAB` | `04-engine.js` | 430 |
| `skip` | `03-ui.js` | 3740 |
| `skipGame` | `05-playback.js` | 126 |
| `skipInning` | `05-playback.js` | 147 |
| `slam` | `17-faceoff-fx.js` | 196 |
| `sleep` | `02-state.js` | 75 |
| `slideIntoBase` | `06-render.js` | 3033 |
| `slotAt` | `03-ui.js` | 3996 |
| `slotDomId` | `03-ui.js` | 3816 |
| `snap` | `09-bgm.js` | 67 |
| `snapFieldersHome` | `06-render.js` | 3086 |
| `spanOf` | `17-faceoff-fx.js` | 321 |
| `spark` | `17-faceoff-fx.js` | 462 |
| `spawnClaimBurst` | `03-ui.js` | 1485 |
| `speedLines` | `17-faceoff-fx.js` | 465 |
| `stadiumForScreen` | `17-faceoff-fx.js` | 56 |
| `stadiumImg` | `06-render.js` | 89 |
| `stage` | `03-ui.js` | 2913 |
| `stage` | `07-main.js` | 261 |
| `stageUrls` | `17-faceoff-fx.js` | 50 |
| `start` | `00-preload.js` | 54 |
| `start` | `03-ui.js` | 4010 |
| `start` | `09-bgm.js` | 1087 |
| `startBallHome` | `06-render.js` | 4748 |
| `startBattle` | `03-ui.js` | 4715 |
| `startBlob` | `00-preload.js` | 66 |
| `startCue` | `09-bgm.js` | 779 |
| `startGame` | `03-ui.js` | 27 |
| `startGamePlay` | `05-playback.js` | 12 |
| `startHeroAmbient` | `03-ui.js` | 141 |
| `startLobbyEvents` | `03-ui.js` | 193 |
| `startMatching` | `03-ui.js` | 4755 |
| `startPoll` | `10-gate.js` | 220 |
| `startTicketTimer` | `02-state.js` | 394 |
| `statNorm` | `06-render.js` | 321 |
| `statsFinal` | `03-ui.js` | 2915 |
| `stealAttemptPct` | `01-data.js` | 47 |
| `stealSuccessPct` | `01-data.js` | 53 |
| `step` | `03-ui.js` | 354 |
| `step` | `03-ui.js` | 2919 |
| `step` | `04-engine.js` | 1386 |
| `step` | `04-engine.js` | 1429 |
| `step` | `07-main.js` | 189 |
| `step` | `16-flags.js` | 321 |
| `stepBtn` | `03-ui.js` | 2527 |
| `stepIntoBox` | `06-render.js` | 2493 |
| `stepUserZoom` | `06-render.js` | 1141 |
| `stomp` | `09-bgm.js` | 291 |
| `stop` | `17-faceoff-fx.js` | 168 |
| `stopAll` | `09-bgm.js` | 1075 |
| `stopHeroAmbient` | `03-ui.js` | 316 |
| `stopLobbyEvents` | `03-ui.js` | 242 |
| `stopTweens` | `06-render.js` | 2331 |
| `strings` | `09-bgm.js` | 685 |
| `subAvailable` | `04-engine.js` | 1185 |
| `sum` | `12-leaderboard.js` | 575 |
| `sum` | `13-season.js` | 172 |
| `sumStat` | `02-state.js` | 474 |
| `sweep` | `17-faceoff-fx.js` | 443 |
| `sweepFailed` | `00-preload.js` | 193 |
| `swingBat` | `06-render.js` | 3412 |
| `switchBoxTab` | `02-state.js` | 500 |
| `switchLbBoard` | `12-leaderboard.js` | 211 |
| `switchMissionTab` | `03-ui.js` | 1608 |
| `switchPostGameTab` | `02-state.js` | 927 |
| `switchProfileTab` | `03-ui.js` | 1966 |
| `switchSeasonTab` | `02-state.js` | 748 |
| `syncCommonNav` | `02-state.js` | 116 |
| `syncCwHeight` | `04-engine.js` | 1493 |
| `syncKeyedList` | `03-ui.js` | 4268 |
| `syncSize` | `06-render.js` | 1483 |
| `syncTacticSpacing` | `04-engine.js` | 1853 |
| `tacBodyNat` | `04-engine.js` | 1888 |
| `tacBodySetH` | `04-engine.js` | 1910 |
| `tacticContentSwap` | `04-engine.js` | 1936 |
| `tacticExpand` | `04-engine.js` | 1268 |
| `tacticOppoHTML` | `01-data.js` | 119 |
| `tacticShrink` | `04-engine.js` | 1264 |
| `tail` | `00-preload.js` | 28 |
| `teamById` | `01-data.js` | 565 |
| `teamColor` | `01-data.js` | 666 |
| `teamCounts` | `01-data.js` | 672 |
| `teamEmblem` | `01-data.js` | 567 |
| `teamEmblemHTML` | `01-data.js` | 569 |
| `teamEmblemSVG` | `01-data.js` | 602 |
| `teamName` | `01-data.js` | 638 |
| `teamOnColor` | `01-data.js` | 649 |
| `teamShort` | `01-data.js` | 566 |
| `teamShort` | `01-data.js` | 659 |
| `teamStatSum` | `04-engine.js` | 687 |
| `teamTextColor` | `01-data.js` | 584 |
| `teardown` | `16-flags.js` | 291 |
| `texOf` | `16-flags.js` | 174 |
| `texOf` | `17-faceoff-fx.js` | 315 |
| `throwArc` | `06-render.js` | 2612 |
| `throwFrom` | `06-render.js` | 2648 |
| `throwMps` | `06-render.js` | 326 |
| `tick` | `00-preload.js` | 262 |
| `tick` | `06-maps.js` | 267 |
| `tick` | `06-render.js` | 3194 |
| `tick` | `09-bgm.js` | 1050 |
| `tick` | `16-flags.js` | 272 |
| `tickBody` | `16-flags.js` | 276 |
| `ticketBuyAd` | `03-ui.js` | 1298 |
| `ticketBuyPoints` | `03-ui.js` | 1309 |
| `ticketRemainMs` | `02-state.js` | 378 |
| `ticketRemainText` | `02-state.js` | 385 |
| `ticketTick` | `02-state.js` | 366 |
| `tierAssetKey` | `01-data.js` | 104 |
| `tierBadgeStyle` | `01-data.js` | 106 |
| `tierBonus` | `01-data.js` | 635 |
| `tierColor` | `01-data.js` | 96 |
| `tierGlow` | `01-data.js` | 205 |
| `tierIcon` | `01-data.js` | 634 |
| `tierInfo` | `01-data.js` | 633 |
| `tierProgress` | `03-ui.js` | 691 |
| `tierRank` | `01-data.js` | 81 |
| `tierRank2` | `07-main.js` | 96 |
| `tierRawBg` | `01-data.js` | 114 |
| `tierTextStyle` | `01-data.js` | 108 |
| `tighten` | `03-ui.js` | 994 |
| `tileName` | `06-maps.js` | 33 |
| `titleById` | `01-data.js` | 1034 |
| `tn` | `16-flags.js` | 48 |
| `to` | `01-data.js` | 597 |
| `to2D` | `16-flags.js` | 265 |
| `toB` | `05-playback.js` | 30 |
| `toBatters` | `04-engine.js` | 332 |
| `toggleAdCard` | `03-ui.js` | 3296 |
| `toggleAutoTactic` | `05-playback.js` | 108 |
| `toggleEquipStadium` | `03-ui.js` | 3412 |
| `toggleFxAll` | `03-ui.js` | 4136 |
| `toggleFxItem` | `03-ui.js` | 4143 |
| `toggleLbInfo` | `12-leaderboard.js` | 305 |
| `toggleLbNear` | `12-leaderboard.js` | 226 |
| `toggleMasterPanel` | `04-engine.js` | 2417 |
| `toggleSetting` | `03-ui.js` | 1922 |
| `toggleTacticFold` | `04-engine.js` | 1273 |
| `toggleUserMasterPanel` | `04-engine.js` | 2179 |
| `tomTone` | `09-bgm.js` | 531 |
| `tone` | `08-audio.js` | 120 |
| `top` | `02-state.js` | 778 |
| `topOverlayHCss` | `06-render.js` | 1435 |
| `toRunner` | `04-engine.js` | 53 |
| `transformPB` | `17-faceoff-fx.js` | 242 |
| `travelMs` | `06-render.js` | 306 |
| `tremolo` | `09-bgm.js` | 623 |
| `triggerBanner` | `06-render.js` | 2167 |
| `triggerFullCount` | `06-render.js` | 1992 |
| `triggerFx` | `06-render.js` | 2152 |
| `tryTriplePlay` | `04-engine.js` | 115 |
| `tryUnlock` | `08-audio.js` | 555 |
| `tweenCamera` | `06-render.js` | 1266 |
| `tweenTo` | `06-render.js` | 2350 |
| `TX` | `06-render.js` | 1236 |
| `TY` | `06-render.js` | 1237 |
| `typeOk` | `03-ui.js` | 3131 |
| `ucPortraitSrc` | `01-portraits.js` | 96 |
| `ucRole` | `01-portraits.js` | 92 |
| `udCardHTML` | `12-leaderboard.js` | 505 |
| `udTeamCounts` | `12-leaderboard.js` | 494 |
| `umAdd` | `04-engine.js` | 2342 |
| `umClearCards` | `04-engine.js` | 2409 |
| `umDailyAll` | `04-engine.js` | 2363 |
| `umDailyReset` | `04-engine.js` | 2359 |
| `umDailyUnclaim` | `04-engine.js` | 2364 |
| `umFullTicket` | `04-engine.js` | 2343 |
| `umGacha` | `04-engine.js` | 2401 |
| `umGiveAllCards` | `04-engine.js` | 2402 |
| `umMailReset` | `04-engine.js` | 2395 |
| `umMission` | `04-engine.js` | 2351 |
| `umResetRecord` | `04-engine.js` | 2350 |
| `umResetSave` | `04-engine.js` | 2411 |
| `umSeasonAll` | `04-engine.js` | 2366 |
| `umSeasonClaimAll` | `04-engine.js` | 2375 |
| `umSeasonReset` | `04-engine.js` | 2394 |
| `umSeasonUnclaim` | `04-engine.js` | 2387 |
| `umSet` | `04-engine.js` | 2332 |
| `umTicketTimer` | `04-engine.js` | 2344 |
| `umTier` | `04-engine.js` | 2345 |
| `umUnlockStadiums` | `04-engine.js` | 2410 |
| `umWeeklyAdvance` | `04-engine.js` | 2399 |
| `umWeeklyNearEnd` | `04-engine.js` | 2400 |
| `umWeeklyReset` | `04-engine.js` | 2397 |
| `umWeeklyToday` | `04-engine.js` | 2398 |
| `uniq` | `00-preload.js` | 146 |
| `uniq` | `api.js` | 205 |
| `unlock` | `08-audio.js` | 70 |
| `unwarm` | `17-faceoff-fx.js` | 479 |
| `up` | `06-render.js` | 1221 |
| `upd` | `03-ui.js` | 4599 |
| `updateBasesFromEvent` | `06-render.js` | 3310 |
| `updateBestRecords` | `02-state.js` | 613 |
| `updateCamera` | `06-render.js` | 1402 |
| `updateChipEdgeFade` | `03-ui.js` | 4609 |
| `updateCount` | `05-playback.js` | 178 |
| `updateDeckSlots` | `03-ui.js` | 3842 |
| `updateHudCount` | `04-engine.js` | 1257 |
| `updateHudNames` | `04-engine.js` | 1247 |
| `updateHudScore` | `04-engine.js` | 1227 |
| `updateHudStatus` | `04-engine.js` | 1251 |
| `updateLobby` | `03-ui.js` | 494 |
| `updateMoraleHUD` | `04-engine.js` | 696 |
| `updateSbStatus` | `05-playback.js` | 162 |
| `updateSegFlow` | `03-ui.js` | 526 |
| `updateSubBtn` | `04-engine.js` | 1200 |
| `updateTeamSetPanel` | `03-ui.js` | 4373 |
| `updateTier` | `07-main.js` | 331 |
| `updateTweens` | `06-render.js` | 2403 |
| `updateZoomUI` | `06-render.js` | 1179 |
| `updMotes` | `17-faceoff-fx.js` | 388 |
| `updParts` | `17-faceoff-fx.js` | 372 |
| `url` | `06-maps.js` | 32 |
| `url` | `17-faceoff-fx.js` | 58 |
| `urlsIn` | `00-preload.js` | 152 |
| `usCloneNode` | `03-ui.js` | 416 |
| `usEnter` | `03-ui.js` | 466 |
| `userBatting` | `04-engine.js` | 2501 |
| `userCharCallupCutscene` | `03-ui.js` | 3049 |
| `userDeckHTML` | `12-leaderboard.js` | 541 |
| `userMasterBodyHTML` | `04-engine.js` | 2215 |
| `userPitching` | `04-engine.js` | 2498 |
| `usHosts` | `03-ui.js` | 415 |
| `usInit` | `03-ui.js` | 454 |
| `usMorphAttrs` | `03-ui.js` | 421 |
| `usMorphKids` | `03-ui.js` | 429 |
| `usPulse` | `03-ui.js` | 475 |
| `usQueue` | `03-ui.js` | 450 |
| `usSnapNow` | `03-ui.js` | 464 |
| `usSrc` | `03-ui.js` | 414 |
| `usSync` | `03-ui.js` | 439 |
| `usVisibleEl` | `03-ui.js` | 487 |
| `val` | `12-leaderboard.js` | 511 |
| `velocity` | `09-bgm.js` | 978 |
| `vEls` | `03-ui.js` | 2914 |
| `viaCanvas` | `17-faceoff-fx.js` | 303 |
| `vis` | `16-flags.js` | 52 |
| `visibleTopOverlays` | `06-render.js` | 1416 |
| `voice` | `09-bgm.js` | 224 |
| `walk` | `00-preload.js` | 171 |
| `walk` | `17-faceoff-fx.js` | 60 |
| `walkPath` | `06-render.js` | 4602 |
| `walkupMs` | `06-render.js` | 2487 |
| `want` | `06-maps.js` | 203 |
| `warm` | `16-flags.js` | 132 |
| `warm` | `17-faceoff-fx.js` | 92 |
| `warmGPU` | `17-faceoff-fx.js` | 478 |
| `was` | `03-ui.js` | 3063 |
| `watch` | `06-maps.js` | 91 |
| `watchLate` | `10-gate.js` | 191 |
| `watchTacticPanel` | `04-engine.js` | 1867 |
| `wave` | `09-bgm.js` | 84 |
| `weeklyCanClaim` | `03-ui.js` | 586 |
| `weeklyCellState` | `03-ui.js` | 605 |
| `weeklyIsFull` | `03-ui.js` | 599 |
| `weeklyNextIndex` | `03-ui.js` | 588 |
| `weeklyNextReward` | `03-ui.js` | 592 |
| `weeklyProgress` | `03-ui.js` | 600 |
| `weeklyRewardText` | `01-data.js` | 928 |
| `whenIdle` | `16-flags.js` | 131 |
| `whoosh` | `08-audio.js` | 208 |
| `widthOf` | `00-layout-width.js` | 39 |
| `worldLevel` | `06-maps.js` | 77 |
| `wrap` | `api.js` | 165 |
| `wrapMine` | `api.js` | 172 |
| `wx` | `06-maps.js` | 274 |
| `wy` | `06-maps.js` | 275 |
| `z` | `17-faceoff-fx.js` | 186 |
| `zeroBusy` | `00-preload.js` | 36 |
| `zoomIn` | `06-render.js` | 1175 |
| `zoomOut` | `06-render.js` | 1176 |
