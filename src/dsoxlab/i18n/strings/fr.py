"""Traductions françaises."""

STRINGS: dict[str, str] = {
    # ── App ───────────────────────────────────────────────────────────────────
    "app_help": "dsoxlab : DevSecOps XL Labs. Pilotez vos labs depuis le terminal.",
    "accueil_baseline": "Des labs vérifiables, pilotés depuis le terminal.",
    "accueil_etat_aucun": "Aucun catalogue installé pour l'instant.",
    "accueil_etat_actif": "Catalogue actif :",
    "accueil_etat_sans_actif": "Des catalogues sont installés, mais aucun n'est actif.",
    "accueil_titre_suite": "La suite",
    "accueil_geste_add": "installer un catalogue de labs",
    "accueil_geste_demo": "un lab, sans rien cloner",
    "accueil_geste_use": "choisir le catalogue actif",
    "accueil_geste_liste": "lister les labs disponibles",
    "accueil_geste_start": "en jouer un, de bout en bout",
    "accueil_geste_doctor": "ce que cette machine peut faire, et ce qui manque",
    "accueil_catalogues_detail":
        "dsoxlab catalog list les décrit un par un",
    "accueil_titre_catalogues": "Catalogues installables",
    "accueil_pied": "dsoxlab --help · dsoxlab fullhelp pour le guide complet",
    "accueil_titre_parcours": "Le parcours entier, si vous préférez le conduire vous-même",
    "accueil_parcours_start": "joue à lui seul toutes les étapes ci-dessous",
    "accueil_parcours_1": "installer un catalogue",
    "accueil_parcours_2": "le rendre actif",
    "accueil_parcours_3": "la clé SSH des machines de lab",
    "accueil_parcours_4": "l'hyperviseur, quand le dépôt en déclare plusieurs",
    "accueil_parcours_5": "monter les machines",
    "accueil_parcours_6": "préparer et ouvrir le lab",
    "accueil_parcours_7": "faire noter votre travail",

    # ── Options globales ──────────────────────────────────────────────────────
    "opt_help":       "Affiche ce message et quitte.",
    "opt_lab_home":   "Racine du catalogue de labs (défaut : détecté automatiquement).",
    "opt_json":           "Sortie JSON, destinée aux programmes (extension d'éditeur, tableau de bord). Aucun autre affichage.",
    "opt_level":      "Filtre par niveau : le champ `level` de chaque lab.yaml",
    "opt_section":
        "Filtre par section : le champ `section` de chaque lab.yaml, ou "
        "`repo.category` du meta.yml quand le lab n'en déclare pas",
    "opt_list_labs_all": "Ignore le contexte actif (dsoxlab use) pour ce listage",
    "opt_list_labs_drafts": "Liste aussi les labs déclarés status: draft, marqués comme tels",
    "opt_scores_ui": "Écrit la vue des résultats d'un lab, filtrée selon sa politique (JSON), seule forme qu'une interface peut lire",
    "scores_ui_exige_lab": "--ui exige --lab ID",
    "opt_course_json": "Écrit le cours en document JSON (Markdown source, sections, position), pour un afficheur qui le met en forme lui-même",
    "opt_challenge_json": "Écrit l'énoncé du challenge en document JSON (Markdown source), pour un afficheur qui le met en forme lui-même",
    "opt_course_drafts": "Affiche le cours d'un lab déclaré status: draft",
    "opt_catalog_list_drafts": "Liste aussi les catalogues que le manifeste marque en brouillon",
    "lab_brouillon_info":
        "{lab_id} est un brouillon (status: draft) : il n'apparaît ni dans "
        "list-labs, ni dans next, ni dans progress, et ses tentatives ne sont ni "
        "exportées ni envoyées par push.",
    "lab_brouillon_marque": "brouillon",
    "catalog_marque_brouillon": "(brouillon)",
    "course_brouillon":
        "{lab_id} est un brouillon (status: draft) : son cours n'est pas encore "
        "publié. Son auteur le lit avec dsoxlab course {lab_id} --drafts",
    "list_labs_vide_par_contexte":
        "Aucun lab ne satisfait à la fois le contexte actif ({label}) et tes "
        "filtres, alors que {count} lab(s) y satisfont sans le contexte.\n"
        "  dsoxlab list-labs --all ...   ignore le contexte pour ce listage\n"
        "  dsoxlab use --reset           l'efface",
    "opt_type":       "Filtre par type : lab, challenge ou capstone",
    "opt_bloc":       "Filtre par numéro de bloc (la position de la section dans le meta.yml)",
    "opt_top":        "Nombre de résultats affichés",
    "opt_doctor_strict":
        "sort en 9 si un contrôle requis échoue, en 10 s'il n'a pas pu être "
        "mesuré (pour un script, pas pour un humain)",
    "opt_fix":        "Tenter la remédiation automatique des composants manquants.",
    "opt_no_pager":   "Tout afficher d'un bloc au lieu de paginer ce qui dépasse l'écran.",
    "opt_use_provider":
        "Provider d'infra à activer (ex. kvm, outscale, incus). "
        "Surchargé par DSOXLAB_PROVIDER. Persisté entre commandes.",
    "opt_provision_prune":
        "Détruire les machines que le state Terraform porte et que ce meta.yml "
        "ne déclare pas (laissées par un autre checkout du même dépôt)",
    "hotes_hors_contrat":
        "Le state Terraform de « {repo} » porte des machines que ce meta.yml ne "
        "déclare pas : {hosts}. Un autre checkout du même dépôt (un clone ou un "
        "worktree git) les a sans doute créées, car les deux partagent le même "
        "state. Les appliquer les détruirait : rien n'a été modifié.",
    "hotes_hors_contrat_geste":
        "Lance `dsoxlab {geste}` depuis le checkout qui les déclare, ou mets "
        "celui-ci à jour (git pull).\nPour les détruire vraiment : "
        "dsoxlab provision --prune",
    "provision_prune_hotes":
        "--prune : ces machines ne sont pas déclarées dans le meta.yml et vont "
        "être détruites : {hosts}",
    "destroy_hotes_hors_contrat":
        "Ce destroy retire aussi des machines que ce meta.yml ne déclare pas : "
        "{hosts}. Un autre checkout du même dépôt s'en sert peut-être encore.",
    "opt_provision_bootstrap":
        "Rejouer le socle du catalogue (infra.bootstrap) même s'il est déjà en "
        "place",
    "bootstrap_starting":
        "Pose du socle du catalogue ({playbook}) sur {count} hôte(s)…",
    "bootstrap_done":
        "Socle en place ({playbook}). Les labs peuvent désormais le supposer.",
    "bootstrap_a_jour":
        "Socle déjà en place et inchangé : rien à rejouer.",
    "hote_en_double":
        "le meta.yml déclare deux fois l'hôte {name} (infra.hosts et "
        "infra.optional_hosts partagent les mêmes noms) : provision échouerait.",
    "bootstrap_absent":
        "le meta.yml déclare infra.bootstrap et le fichier n'est pas là : {path}",
    "bootstrap_oublie":
        "Le socle du catalogue est oublié : le prochain provision le reposera.",
    "bootstrap_hors_depot":
        "infra.bootstrap doit rester dans le catalogue : {path} en sort",
    "bootstrap_echoue":
        "Le socle du catalogue a échoué : {error}",
    "bootstrap_echoue_suite":
        "Les machines sont debout, et elles ne sont pas utilisables en l'état : "
        "les labs supposent ce socle. Lisez le déroulé ci-dessus, puis rejouez-le "
        "avec dsoxlab provision --bootstrap.",
    "opt_provision_host":
        "Cible une seule VM (fqdn du meta.yml). Répétable. Si absent, applique "
        "tout le plan. Les ressources partagées (réseau, images de base) sont "
        "gérées par Terraform en cascade.",
    "opt_destroy_host":
        "Restreint la cible Terraform à un fqdn du meta.yml. Répétable. "
        "ATTENTION : Terraform détruit aussi tout ce qui dépend de la cible, "
        "donc cette option n'isole PAS une VM des autres. Pour récupérer une "
        "machine, préférer destroy complet + provision.",
    "opt_yes":        "Confirme sans demander",
    "opt_filter_lab": "Filtre par lab",

    # ── Aides des commandes ───────────────────────────────────────────────────
    "cmd_use_help":       "Définit le contexte actif (section et/ou niveau par défaut). Utilisez --reset pour l'effacer.",
    "cmd_use_arg":        "Contexte actif : section ou section/niveau (ex: linux, linux/l1, ansible/l2)",
    "opt_use_reset":      "Efface le contexte actif.",
    "opt_target":         "Nom de la cible d'exécution par défaut (doit matcher runtime.targets[].name dans lab.yaml).",
    "opt_run_target":     "Cible pour cette exécution (override le défaut de 'use'). Doit matcher un runtime.targets[].name.",
    "opt_run_immersive": "Ouvre un espace Zellij local avec cours, challenge, validation et terminal (bêta).",
    "immersive_missing": "Zellij est absent. Installez-le avec : dsoxlab doctor --fix --zellij (sans sudo), ou relancez sans --immersive.",
    "immersive_plugin_missing": "Le plugin WASM local indiqué par DSOXLAB_ZELLIJ_PLUGIN est introuvable. Vérifiez le chemin ou retirez cette variable.",
    "immersive_plugin_invalid": "Le fichier du plugin ne possède pas un en-tête WebAssembly valide.",
    "immersive_nouveau_terminal": "Terminal 2",
    "immersive_console_wsl":
        "WSL sans Terminal Windows : la console Windows standard affiche les emoji "
        "en carrés et peut écrire du texte brut. Le Terminal Windows est conseillé "
        "(F9 ouvre un second terminal, F10 quitte).",
    "immersive_nested": "Quittez la session Zellij actuelle avant de lancer --immersive.",
    "immersive_tty": "Le mode immersif nécessite un terminal interactif.",
    "tui_missing": "Zellij est absent. Installez-le avec : dsoxlab doctor --fix --zellij (sans sudo). Chaque lab se joue aussi sans lui : dsoxlab start <lab>.",
    "tui_nested": "Quittez la session Zellij actuelle avant de lancer dsoxlab tui.",
    "tui_zellij_trop_ancien": "Zellij {version} est trop ancien pour l'espace de formation : {minimum} minimum. dsoxlab doctor --fix --clients installe la bonne version.",
    "immersive_zellij_trop_ancien": "Zellij {version} est trop ancien pour --immersive : {minimum} minimum. dsoxlab doctor --fix --clients installe la bonne version.",
    "detail_zellij_trop_ancien": "zellij {version}, trop ancien : {minimum} minimum",
    "detail_zellij_illisible": "version de zellij illisible : {sortie}",
    "tui_nested_sans_espace": "L'espace de formation n'est pas ouvert : quittez cette session Zellij, puis lancez dsoxlab tui.",
    "tui_deja_dans_l_espace": "Vous êtes déjà dans l'espace de formation : retour au tableau de bord.",
    "tui_tty": "L'espace de formation nécessite un terminal interactif.",
    "immersive_invalid_argument": "Un argument contient des caractères de contrôle incompatibles avec KDL.",
    "immersive_vm_only": "Le mode immersif ne prend pas en charge le type de ce lab : relancez-le sans --immersive.",
    "immersive_challenge": "Challenge",
    "immersive_course": "Cours",
    "immersive_check": "Validation - Entrée pour lancer",
    "immersive_terminal": "SSH - F6 colonne / F7 F8 panneau / F10 quitter",
    "immersive_local_terminal": "Terminal local - F6 colonne / F7 F8 panneau / F10 quitter",
    "immersive_failed": "Zellij a quitté avec le code {code}. Le lab reste prêt ; vous pouvez utiliser le mode CLI habituel.",
    "opt_check_target":   "Cible sur laquelle valider (override la cible de session). Doit matcher un runtime.targets[].name : les tests tournent sur cet hôte.",
    "unknown_target":     "Cible '{target}' inconnue pour ce lab. Cibles déclarées : {declared}.",
    "run_cible_non_montee": "Ce lab vise {hosts}, qui ne tourne pas : cette machine n'a pas été montée (un provision limité par --host, ou une mémoire qui ne suffit pas pour tout le catalogue). Rien n'a été joué.\nMontez-la, puis relancez le lab :\n  {command}",
    "run_machine_autre_clone": "{host} a été montée depuis {source}, dont la clé SSH n'est pas celle de ce catalogue ({here}) : dsoxlab ne peut pas s'y connecter. Rien n'a été joué.",
    "run_machine_autre_clone_gestes": "Jouez le lab depuis le catalogue qui possède la machine :\n  cd {source} && dsoxlab start {lab_id}\nou retirez la machine depuis ce catalogue, puis relancez ici :\n  dsoxlab destroy --lab-home {source}",
    "infra_not_provisioned": "Ce lab a besoin d'une VM, et aucune ne tourne : l'infrastructure du lab n'est pas provisionnée.\nMonte-la d'abord :\n  dsoxlab provision",
    "opt_lang":           "Langue pour le contenu des labs (ex: en, fr). Remplace l'auto-détection.",
    "cmd_list_labs_help": "Liste tous les labs disponibles (filtrés par contexte actif si défini).",
    "cmd_progress_help": "Affiche la progression par bloc (labs complétés, score moyen, challenges et capstones).",
    "cmd_next_help":     "Recommande le prochain lab ou challenge à compléter dans le contexte actif.",
    "cmd_show_help":      "Affiche le détail et le statut d'un lab.",
    "cmd_show_arg":       "Identifiant du lab (ex: l1-01-navigation-fichiers)",
    "cmd_guide_help":     "Affiche l'URL du guide en ligne du lab.",
    "cmd_guide_arg":      "Identifiant du lab (optionnel si un lab est actif)",
    "cmd_guide_opt_print": "Affiche l'URL. Conservé pour les scripts : c'est ce que la commande fait par défaut.",
    "guide_opening":      "Ouverture du guide de {lab_id} dans le navigateur…",
    "guide_no_url":       "Le lab {lab_id} ne déclare pas de doc_url : aucun guide à ouvrir.",
    "guide_no_browser":   "Aucun navigateur n'a pu être ouvert. Copiez l'URL ci-dessus.",
    "workspace_external_invalid": "Saisissez une URL Git HTTPS sans identifiants intégrés, paramètres ni fragment.",
    "workspace_external_url": "URL Git HTTPS (vide pour annuler) : ",
    "workspace_external_trust": "Un catalogue peut exécuter du code sur votre poste lorsque vous jouez ses labs. Installez uniquement des catalogues de confiance.",
    "workspace_external_confirm": "Installer ce catalogue ? [oui/non] ",
    "workspace_update_failed": "Échec de la mise à jour du catalogue.",
    "workspace_update_all_counts": "Mises à jour : {updated} réussies, {skipped} ignorées (lab actif), {failed} en échec.",
    "workspace_update_unmeasured": "Catalogue mis à jour ; inventaire des labs indisponible.",
    "workspace_update_counts": "Catalogue mis à jour : {added} nouveaux, {removed} retirés, {total} disponibles.",
    "workspace_setting_value": "Nouvelle valeur pour {setting} (vide pour annuler) : ",
    "workspace_target_required": "Choisissez une cible d’exécution valide.",
    "workspace_unmanaged": "Catalogue non géré",
    "workspace_finish_first": "Nettoyez ou terminez d’abord le lab actif",
    "workspace_lab_missing": "Lab indisponible",
    "workspace_resume_first": "Ce lab est déjà actif : reprenez-le",
    "workspace_no_preparation": "Aucun environnement correspondant",
    "workspace_cli_recover": "Utilisez la CLI pour récupérer l’environnement actif",
    "workspace_guide_restricted": "L’accès aux ressources externes est restreint",
    "workspace_bad_action": "Action non prise en charge",
    "workspace_catalog_missing": "Catalogue indisponible",
    "workspace_installed": "Catalogue déjà installé",
    "workspace_install_first": "Installez d’abord le catalogue",
    "workspace_no_portal": "Ce catalogue ne propose pas de portail compatible",
    "workspace_login_first": "Connectez-vous d’abord à ce portail",
    "workspace_bad_request": "Transfert invalide",
    "workspace_confirm_remove": "Supprimer le catalogue et ses fichiers locaux ? [oui/non] ",
    "workspace_cancelled": "Annulé",
    "workspace_exit": "{action} : code de sortie {code}",
    "workspace_return": "Entrée : retour à l'espace de formation",
    "workspace_plugin_required": "Le plugin WASM DSOXLab est requis ; installez le paquet qui l’embarque.",
    "workspace_refused": "Action refusée : {detail}",
    "workspace_bad_receipt": "Accusé de réception indisponible",
    "workspace_push_failed": "Envoi échoué ({code})",
    "workspace_push_written": "Envoi confirmé : {added} ajoutées, {duplicates} doublons, {excluded} écartées, {total} sur le site",
    "workspace_push_current": "Déjà à jour : {added} ajoutées, {duplicates} doublons, {excluded} écartées, {total} sur le site",
    "cmd_tui_help": "Ouvre l’espace de formation interactif (catalogues, labs et compte). Bêta.",
    "cmd_start_help":
        "Jouer un lab de bout en bout : contexte, prérequis, infrastructure si "
        "besoin, puis la session. Chaque étape est annoncée avec la commande "
        "unique qui la rejoue seule.",
    "cmd_start_arg":
        "Identifiant du lab. Omis, celui que « next » suggère dans la section "
        "active.",
    "start_plan":
        "[bold]Démarrage de {lab_id}[/bold] : {total} étapes, chacune annoncée "
        "avec sa commande.",
    "start_step":
        "\n[bold cyan]▶ {number}/{total} · {name}[/bold cyan]  [dim]({command})[/dim]",
    "start_step_context":  "contexte actif",
    "start_step_deps":     "prérequis",
    "start_step_infra":    "infrastructure",
    "start_step_lab":      "préparation et session",
    "start_step_failed":
        "L'étape {number}/{total} ({name}) a échoué. Rien au-delà n'a été tenté.",
    "start_step_retry":
        "Rejoue cette étape seule : {command}",
    "start_context_set":   "  section posée sur « {section} »",
    "start_context_already":
        "  déjà sur « {section} », rien à poser",
    "start_deps_ok":       "  {count} contrôles requis, tous verts",
    "start_deps_failing":  "  il manque : {components}",
    "start_deps_remede":   "    pour réparer : {command}",
    "start_cle_ssh_creee": "  clé SSH du catalogue créée : {path}",
    "start_cle_ssh_echec": "  la clé SSH du catalogue n'a pas pu être créée : {detail}",
    "start_infra_already":
        "  déjà provisionnée : les hôtes déclarés ont une adresse, rien à "
        "remonter",
    "start_suggested":
        "Aucun lab nommé, on prend celui que « next » suggère : {lab_id}",
    "start_no_suggestion":
        "Tous les labs de la section active portent déjà une note : rien à "
        "démarrer. Nomme un lab pour le rejouer, ou élargis le contexte avec "
        "« dsoxlab use ».",
    "cmd_run_help":       "Prépare et démarre l'environnement du lab.",
    "cmd_resume_help": "Reprend le dernier lab préparé sans rejouer sa préparation.",
    "resume_missing_workdir": "Le répertoire de travail n'existe plus. Aucune reprise automatique.",
    "resume_missing_infra": "Le state Terraform préparé est introuvable.",
    "resume_no_preparation": "Aucune préparation active compatible. Démarrez un lab avec dsoxlab start ou run.",
    "resume_environment_changed": "L'environnement préparé a changé. Reprise refusée pour protéger votre travail.",
    "resume_provider_changed": "Le provider a changé. Sélectionnez le provider initial : {provider}.",
    "resume_services_stopped": "Services indisponibles : {services}. Aucun redémarrage automatique.",
    "resume_marker_error": "Impossible de gérer la trace de reprise : {detail}",
    "resume_hosts_unavailable": "Machines indisponibles : {hosts}. Aucun provisionnement automatique.",
    "resume_opening": "Reprise de {lab_id}, sans préparation.",
    "resume_session_failed": "La session a quitté avec le code {code}.",
    "cmd_run_arg":        "Identifiant du lab",
    "cmd_course_help":    "Affiche tout le cours ; --section, --next ou --prev en servent une section à la fois.",
    "cmd_course_arg":    "Identifiant du lab (optionnel si un lab est actif en session)",
    "cmd_course_opt_section": "Section à afficher : numéro (1, 2 …) ou identifiant (navigation, permissions …).",
    "cmd_course_list":   "Liste tous les labs et indique si un cours (README.md) est disponible.",
    "course_toc_title":  "Cours : {title}",
    "course_toc_col_n":  "#",
    "course_toc_col_id": "ID section",
    "course_toc_col_title": "Titre",
    "course_toc_tip":    "Lire une section : [bold]dsoxlab course {id} --section <n>[/bold]",
    "course_toc_deduit":
        "Sommaire déduit des titres du cours. Tout d'un bloc : dsoxlab course {id} --all",
    "cmd_course_opt_next": "Passer à la section suivante (incrémente la position sauvegardée).",
    "audit_mission_sans_validation":
        "La mission ne dit pas comment valider. Y ajouter : dsoxlab check <id>",
    "audit_aucun_test":
        "Aucun test : rien ne prouve le travail, et le score sera toujours nul.",
    "audit_asserts_sans_message":
        "{sans} assertions sur {total} n'ont pas de message : l'apprenant verra "
        "quels tests échouent, et rien sur ce qu'il doit corriger.",
    "audit_messages_melanges":
        "{bilingues} messages d'assertion sur {total} seulement portent les deux "
        "langues : les autres échecs ne parlent qu'une langue, quel que soit "
        "l'apprenant. Le conftest.py du catalogue fournit message(en=..., fr=...).",
    "audit_tests_illisibles":
        "Le fichier de tests n'est pas du Python valide : rien n'a pu être compté, "
        "et pytest ne le chargera pas davantage : {raison}",
    "audit_cours_absent":
        "Aucun cours (README.md) : la mission arrive sans rien pour la préparer.",
    "audit_cours_indivisible":
        "{lignes} lignes de cours que même le découpage automatique n'ouvre pas : "
        "ajouter des titres, ou un course.yaml.",
    "audit_aucun_indice":
        "Aucun indice (challenge/hints.yaml) : un apprenant bloqué n'a que la solution ou l'abandon.",
    "audit_titre": "Ce qu'un apprenant ne trouvera pas tout seul",
    "audit_colonne_lab": "Lab",
    "audit_colonne_constat": "Constat",
    "audit_rien_a_signaler":
        "Les {count} labs examinés donnent à l'apprenant de quoi faire le travail.",
    "audit_resume":
        "{labs} labs examinés : {manques} manque(s), {attentions} point(s) d'attention.",
    "audit_resume_assertions":
        "{total} assertions : {sans} sans message, {monolingues} dans une seule "
        "langue, {bilingues} dans les deux.",
    "audit_helper_injoignable":
        "{count} message(s) bilingue(s) ne peuvent pas s'exécuter : le nom "
        "`message` n'est pas importé dans le module, ou une variable locale du "
        "même nom le masque. Le fichier de tests se charge et pytest le "
        "collecte ; l'apprenant est le premier à le découvrir, sous la forme "
        "d'une trace Python au lieu du message.",
    "audit_suite_export":
        "La pertinence pédagogique ne se mesure pas : pour la faire relire, "
        "dsoxlab instructor audit --export dossier.md",
    "audit_export_ecrit": "Dossier de relecture écrit dans {path} ({lignes} lignes)",
    "audit_dossier_titre": "Dossier de relecture d'un catalogue dsoxlab",
    "audit_dossier_intro":
        "Ce dossier rassemble {count} labs, chacun avec son cours, sa mission et "
        "ses tests, dans l'ordre où un apprenant les rencontre. Il ne porte aucun "
        "jugement : il existe pour qu'une relecture puisse en porter un.",
    "audit_dossier_niveau": "Niveau",
    "audit_dossier_runtime": "Runtime",
    "audit_dossier_competences": "Compétences visées",
    "audit_dossier_cours": "Le cours",
    "audit_dossier_mission": "La mission",
    "audit_dossier_tests": "Ce que les tests exigent",
    "audit_dossier_vide": "(absent)",
    "cmd_instructor_audit_help":
        "Ce qu'un apprenant ne trouvera pas tout seul dans ce catalogue.",
    "opt_audit_export":
        "Écrit un dossier de relecture (cours, mission, tests) dans ce fichier.",
    "course_section_ouverture": "Ouverture",
    "cmd_course_opt_all":
        "Affiche tout le cours d'un bloc (le défaut depuis la 0.9.10 ; gardé pour les scripts).",
    "cmd_course_opt_prev": "Revenir à la section précédente (décrémente la position sauvegardée).",
    "course_nav_progress": "Section {pos}/{total}",
    "course_nav_prev":     "← [bold]dsoxlab course {id} --prev[/bold]",
    "course_nav_next":     "→ [bold]dsoxlab course {id} --next[/bold]",
    "course_end_title":    "Fin du cours : {id}",
    "course_end_body":     "Vous avez lu les [bold]{total}[/bold] sections du cours.\n\nPassez au challenge : [bold cyan]dsoxlab challenge {id}[/bold cyan]",
    "course_section_not_found": "Section '{name}' introuvable. Utilisez [bold]dsoxlab course {id}[/bold] pour lister les sections.",
    "course_section_file_missing": "Fichier de section introuvable : {file}",
    "cmd_challenge_help": "Affiche la mission du challenge (challenge/README.md).",
    "cmd_challenge_arg":  "Identifiant du lab (optionnel si un lab est actif en session)",
    "cmd_hint_help":      "Affiche le prochain indice du challenge (son coût réduit le maximum de points atteignable).",
    "opt_hint_json": "Écrire l'indice en document JSON, pour un lecteur qui demande confirmation avant de le facturer",
    "opt_hint_info": "Avec --json : annoncer le prochain indice et son coût, sans rien facturer",
    "hint_info_sans_json": "--info n'a de sens qu'avec --json.",
    "cmd_hint_arg":       "Identifiant du lab (optionnel si un lab est actif en session)",
    "cmd_check_help":     "Exécute les tests, calcule le score (hints déduits) et enregistre le résultat.",
    "cmd_check_arg":      "Identifiant du lab (optionnel si un lab est actif en session)",
    "cmd_submit_help":    "Soumission finale : lance les tests, enregistre le score, puis tapez 'exit' pour quitter la session.",
    "cmd_submit_arg":     "Identifiant du lab (optionnel si un lab est actif en session)",
    "securite_identifiant_vide": "une valeur vide",
    "securite_identifiant_trop_long":
        "{length} caractères, soit plus que les {max} permis",
    "securite_identifiant_caractere":
        "un caractère interdit ({code}) : une commande, une surcharge de "
        "direction ou un caractère de largeur nulle",
    "export_identifiant_refuse":
        "Export impossible : {field} porte {reason}.",
    "export_identifiant_refuse_suite":
        "Ce document est fait pour être remis à un portail, qui refusera un "
        "tel identifiant. Corrigez-le dans le catalogue plutôt que d'envoyer "
        "quelque chose que personne ne pourra lire : un identifiant fait de 1 "
        "à 128 caractères, sans caractère de contrôle, sans surcharge de "
        "direction et sans caractère de largeur nulle.",
    "cmd_export_help":
        "Exporter tous les résultats en un document JSON, pour les relire ailleurs",
    "opt_export_json":
        "Accepté par cohérence ; cette commande rend toujours du JSON",
    "opt_export_lab":
        "La dernière tentative enregistrée de ce lab seulement, dans le même "
        "document avec count: 1",
    "opt_export_out":
        "Écrire le document dans ce fichier au lieu de la sortie standard",
    "opt_export_force":
        "Écraser le fichier de sortie s'il existe déjà",
    "remise_portail_declare":
        "Portail déclaré par ce catalogue :",
    "remise_rien_envoye":
        "Rien n'a été envoyé par dsoxlab. Ouvrez ou copiez ce lien pour ajouter "
        "le résultat :",
    "remise_portail_refuse":
        "Ce catalogue déclare un portail inutilisable : {reason}. Aucun lien "
        "n'est affiché ; dsoxlab export écrit la même preuve dans un fichier.",
    "remise_charge_trop_grande":
        "La preuve ne tient pas dans un fragment d'URL ({size} caractères, "
        "{max} au plus). Employez dsoxlab export --lab <id> --out preuve.json.",
    "preuve_sans_tentative":
        "Aucun résultat enregistré pour {lab_id} : il n'y a pas encore de "
        "preuve à remettre. Jouez d'abord dsoxlab submit {lab_id}.",
    "preuve_lab_brouillon":
        "{lab_id} est un brouillon (status: draft) : il n'est pas publié, donc "
        "ses tentatives ne produisent aucune preuve.",
    "preuve_lab_validation":
        "{lab_id} défend un guide publié et ne note personne : il ne produit "
        "aucune preuve de pratique.",
    "export_fichier_existe":
        "{path} existe déjà.",
    "export_fichier_existe_suite":
        "Une preuve remplacée en silence est une preuve perdue. Passez --force "
        "pour l'écraser, ou choisissez un autre nom.",
    "export_fichier_lien":
        "{path} est un lien symbolique : écrire là écrirait ailleurs, à un "
        "endroit que vous n'avez pas nommé.",
    "export_fichier_erreur":
        "Impossible d'écrire {path} : {error}",
    "export_fichier_ecrit":
        "{count} résultat(s) écrit(s) dans {path}",
    "cmd_scores_help":    "Affiche l'historique des scores enregistrés.",
    "cmd_reset_help":     "Remet le lab à l'état initial (clean + redémarrage).",
    "cmd_reset_arg":      "Identifiant du lab",
    "cmd_clean_help":     "Supprime toutes les ressources créées par le lab.",
    "cmd_clean_arg":      "Identifiant du lab",
    "cmd_validate_help":  "Vérifie la structure et les métadonnées de tous les labs.",
    "cmd_doctor_help":    "Diagnostique l'environnement (runtimes, outils, labs détectés).",
    "opt_verbose":
        "Détaille ce que fait le moteur, sur la sortie d'erreur. Répétable : -v pour les informations, -vv pour le détail complet. C'est une option globale : elle se place AVANT la commande (dsoxlab -v check <lab>).",
    "opt_debug":      "Équivaut à -vv. Le journal complet est de toute façon écrit dans ~/.local/state/dsoxlab/dsoxlab.log.",
    "opt_version_help":   "Affiche la version de dsoxlab et quitte.",
    "cmd_install_help":   "Déprécié : utilise « dsoxlab completion install ». Installe l'auto-complétion.",
    "cmd_demo_help":
        "Installe un catalogue de démonstration et joue un premier lab, sans "
        "rien cloner ni provisionner.",
    "opt_demo_force":
        "Réinstalle par-dessus, en perdant la progression et les réponses déjà "
        "présentes.",
    "demo_installee":  "Catalogue de démonstration installé dans {path}",
    "demo_deja_installee":
        "Le catalogue de démonstration est déjà installé dans {path}.",
    "demo_deja_installee_suite":
        "Il contient peut-être votre progression et vos réponses, donc rien "
        "n'a été touché.\n"
        "Pour le reprendre : cd {path} && dsoxlab list-labs\n"
        "Pour repartir de zéro : dsoxlab demo --force",
    "demo_echec":      "Installation impossible : {error}",
    "demo_suite":
        "Pour commencer, depuis n'importe quel répertoire :\n"
        "  dsoxlab course {lab}\n"
        "  dsoxlab run {lab}\n"
        "Puis, une fois la mission remplie : dsoxlab check {lab}",
    "demo_repertoire":
        "Les fichiers du lab sont dans {path}",

    # ── catalog : découvrir, installer et retrouver un catalogue ────────────
    "cmd_lab_status_help":
        "Où en est le lab actif : non commencé, prêt, en cours, tenté, validé.",
    "arg_lab_id_optionnel":
        "Identifiant du lab. Par défaut, le lab actif.",
    "lab_state_not_started": "non commencé",
    "lab_state_not_started_detail":
        "Rien n'est encore préparé. Commence : dsoxlab run {lab}",
    "lab_state_ready": "prêt",
    "lab_state_ready_detail": "Environnement préparé, rien n'y a été touché : {path}",
    "lab_state_in_progress": "en cours",
    "lab_state_in_progress_detail": "Le travail a commencé dans {path}",
    "lab_state_in_progress_vm":
        "Préparé, le travail se fait sur la machine du lab.",
    "lab_state_validated": "validé",
    "lab_state_validated_detail": "Note obtenue : {score} / {max}",
    "lab_state_attempted": "tenté",
    "lab_state_attempted_detail":
        "Meilleure note : {score} / {max}. Aucune tentative n'a encore réussi tous les contrôles.",
    "lab_state_degraded": "dégradé",
    "lab_state_docker_absent":
        "docker n'est pas installé : ce lab déclare des services et ne peut "
        "pas être joué en l'état",
    "lab_state_docker_muet":
        "le moteur Docker ne répond pas : ce lab déclare des services et ne "
        "peut pas être joué tant qu'il ne redémarre pas",
    "lab_state_degraded_detail":
        "Un service déclaré ne tourne plus : {services}. "
        "Relance-le : dsoxlab run <lab>",
    "status_aucun_lab_actif":
        "Aucun lab actif dans ce catalogue. Choisis-en un : dsoxlab run <lab>",
    "status_voir_infra":
        "Pour l'état de l'infrastructure, c'est désormais : dsoxlab infra status",
    "status_titre": "État du lab : {lab_id}",
    "status_hote_muet": "{fqdn} : {cause}",
    "cmd_infra_help": "Commandes d'infrastructure du catalogue.",

    # ── new : créer un squelette conforme au contrat ────────────────────────
    "provision_incomplet":
        "Des hôtes n'ont pas répondu dans le délai imparti : "
        "l'infrastructure existe, mais elle n'est pas utilisable en l'état.",
    "provision_incomplet_suite":
        "Relance dsoxlab provision : il reprend sans rien recréer. Si le délai "
        "est trop court pour cette machine, allonge-le : "
        "DSOXLAB_HOST_READY_TIMEOUT=360 dsoxlab provision",
    "labs_table_colonnes_masquees":
        "{masquees} colonnes sur {total} sont masquées, faute de largeur : "
        "dsoxlab list-labs --long les affiche toutes.",
    "opt_labs_long":
        "Affiche toutes les colonnes, même si le terminal est trop étroit.",
    "check_echecs_de_tests":
        "Ce qui reste à faire, d'après les tests :",
    'check_detail_epreuve_indisponible':
        "C'est une épreuve : le détail des tests n'est pas disponible, seul le verdict par critère l'est.",
    "check_critere_non_satisfait": "non satisfait",
    "check_critere_non_evalue": "non évalué : vérification impossible",
    "check_critere_non_evalue_cause": "non évalué : la préparation du test a échoué",
    "check_sortie_complete":
        "La sortie complète des tests : dsoxlab -v check {lab_id}",
    "check_rien_mesure":
        "Aucun test n'a pu être collecté : rien n'a été mesuré, et rien n'est "
        "enregistré.",
    "check_rien_mesure_suite":
        "Regarde la sortie ci-dessus : un conftest.py qui lève, une machine "
        "injoignable ou une dépendance absente empêchent pytest de démarrer. "
        "Ce n'est pas un exercice raté.",
    "cmd_new_help":
        "Crée un catalogue ou un lab conforme au contrat, prêt à remplir.",
    "cmd_new_catalog_help":
        "Crée un catalogue vide mais complet : meta.yml, labs/, ssh/, conftest.py, "
        "workflows de CI et de release, pre-commit, gouvernance et ses propres tests.",
    "cmd_new_lab_help":
        "Crée un lab conforme, découvert dès le prochain list-labs.",
    "arg_new_id": "Identifiant, en minuscules, sans espace.",
    "opt_new_dans": "Répertoire où créer le catalogue. Défaut : le répertoire courant.",
    "opt_new_github":
        "Propriétaire GitHub (compte ou organisation) du dépôt <propriétaire>/<id>. "
        "Sert aux badges du README et aux commandes de RELEASING.",
    "opt_new_runtime":
        "Runtime du lab : shell (atelier local) ou vm (machine dédiée).",
    "scaffold_catalogue_cree": "Catalogue « {name} » créé dans {path}",
    "scaffold_socle_pose":
        "{count} fichiers écrits : le README de référence dans les deux "
        "langues, les documents de gouvernance, un conftest.py avec le helper "
        "bilingue message(), la CI avec la chaîne de sécurité (zizmor, "
        "actionlint, poutine, parité pre-commit, CodeQL), les workflows de "
        "release, Scorecard et Plumber qui alimentent les badges du README, "
        "Dependabot, CODEOWNERS, les gabarits d'issue et les garde-fous du dépôt.",
    "scaffold_licence_posee":
        "LICENSE porte CC BY 4.0, la licence de la collection. Remplace le "
        "fichier si ton catalogue en emploie une autre : GitHub ne reconnaît "
        "une licence qu'à son texte officiel nu.",
    "scaffold_lab_section":
        "Inscrit dans la section « {section} » du meta.yml. Cette position est "
        "l'ordre pédagogique, celui que suit « dsoxlab next ».",
    "scaffold_lab_sans_section":
        "La forme du meta.yml n'a pas été reconnue : le lab n'est inscrit dans "
        "AUCUNE section. Il est jouable, mais il n'a aucune place dans la "
        "progression. Ajoute son chemin sous une entrée sections[].labs[].",
    "scaffold_catalogue_suite":
        "Pour commencer :\n"
        "  cd {path}\n"
        "  uv lock               # le verrou, qu'un hook contrôle au commit\n"
        "  dsoxlab new lab <id>\n"
        "  dsoxlab validate-structure",
    "scaffold_lab_cree": "Lab « {name} » créé dans {path} ({runtime})",
    "scaffold_lab_suite":
        "Il est déjà conforme, et ses tests échouent tant qu'ils ne sont pas "
        "écrits :\n"
        "  dsoxlab list-labs\n"
        "  dsoxlab validate-structure\n"
        "Remplis ensuite challenge/README.md, puis challenge/tests/test_functional.py.",
    "scaffold_id_invalide":
        "« {name} » ne peut pas servir d'identifiant : minuscules, chiffres, "
        "point, tiret et souligné seulement.",
    "scaffold_github_invalide":
        "« {name} » ne peut pas être un propriétaire GitHub : lettres, "
        "chiffres et tirets isolés seulement, 39 caractères au plus, sans "
        "tiret en tête ni en queue.",
    "scaffold_github_a_remplacer":
        "Pas de --github : les badges du README et les commandes de RELEASING "
        "portent l'emplacement <owner>. Remplace-le par le compte ou "
        "l'organisation GitHub qui hébergera {name}, ou recrée le catalogue "
        "avec --github <propriétaire>.",
    "scaffold_existe_deja":
        "{path} existe déjà. Choisis un autre identifiant, ou retire ce "
        "répertoire : un squelette n'écrase jamais du travail.",
    "scaffold_runtime_inconnu":
        "Runtime « {name} » inconnu. Valeurs possibles : {connus}.",
    "scaffold_hors_catalogue":
        "{path} n'est pas un catalogue : aucun meta.yml à sa racine. "
        "Place-toi dans un catalogue, ou crées-en un : dsoxlab new catalog <id>",

    "cmd_catalog_help":
        "Découvre, installe et met à jour les catalogues de labs.",
    "cmd_catalog_list_help":
        "Liste les catalogues connus et ceux qui sont installés.",
    "cmd_catalog_add_help":
        "Installe un catalogue par son nom ou par l'URL de son dépôt.",
    "cmd_catalog_update_help":
        "Met à jour un catalogue installé (tous, si aucun n'est nommé).",
    "cmd_catalog_remove_help":
        "Retire un catalogue installé.",
    "arg_catalog_reference":
        "Identifiant du manifeste (dsoxlab catalog list), ou URL d'un dépôt git.",
    "arg_catalog_id":
        "Identifiant d'un catalogue installé.",
    "cmd_catalog_use_help":
        "Choisit le catalogue actif, celui qu'on utilise hors de son répertoire.",
    "opt_catalog_force":
        "Réinstaller par-dessus un catalogue déjà présent (le travail y est perdu).",
    "catalog_titre_connus": "Catalogues connus",
    "catalog_titre_installes": "Catalogues installés",
    "catalog_col_id": "Identifiant",
    "catalog_col_description": "Description",
    "catalog_col_depot": "Dépôt",
    "catalog_col_chemin": "Chemin",
    "catalog_col_actif": "Actif",
    "catalog_aucun_installe":
        "Aucun catalogue installé. Installe-en un : dsoxlab catalog add <id>",
    "catalog_installation": "Installation de {name} depuis {url}…",
    "catalog_installe":
        "Catalogue « {name} » installé dans {path}, et rendu actif.",
    "catalog_collections_manquantes":
        "Ce catalogue a besoin de collections Ansible qui ne sont pas installées\u00a0: {names}",
    "catalog_collections_geste":
        "Installe-les avant de jouer un lab\u00a0: {command}",
    "catalog_installe_suite":
        "Il est utilisable depuis n'importe quel répertoire :\n"
        "  dsoxlab list-labs\n"
        "  dsoxlab next",
    "catalog_actif_defini": "Catalogue actif : « {name} » ({path})",
    "catalog_retire": "Catalogue « {name} » retiré ({path}).",
    "catalog_a_jour": "Catalogue « {name} » à jour.",
    "catalog_mis_a_jour": "Catalogue « {name} » mis à jour : {detail}",
    "catalog_inconnu":
        "Catalogue « {name} » inconnu. Liste-les : dsoxlab catalog list, "
        "ou donne l'URL de son dépôt.",
    "catalog_absent":
        "Aucun catalogue « {name} » installé. Vois : dsoxlab catalog list",
    "catalog_deja_installe":
        "Le catalogue « {name} » est déjà installé dans {path}. "
        "Mets-le à jour (dsoxlab catalog update {name}), ou réinstalle-le "
        "avec --force, ce qui perd la progression et le travail qui s'y trouvent.",
    "catalog_git_absent":
        "git est absent : « catalog add » clone un dépôt et ne peut pas "
        "fonctionner sans lui. Installe-le, puis relance la commande.",
    "catalog_clone_echec":
        "Le clone de {url} a échoué :\n{detail}",
    "catalog_sans_meta":
        "Le dépôt {url} ne porte pas de meta.yml à sa racine : ce n'est pas "
        "un catalogue dsoxlab.",
    "catalog_id_invalide":
        "« {name} » ne peut pas servir d'identifiant de catalogue.",
    "catalog_update_echec":
        "La mise à jour de « {name} » a échoué :\n{detail}",

    "cmd_support_help":
        "Produit un rapport de diagnostic anonymisé, à coller dans une issue.",
    "opt_support_log_lines":
        "Nombre de lignes de journal à joindre (0 pour n'en joindre aucune).",
    "support_hint":
        "Collez ce rapport dans votre issue. Il ne contient ni chemin personnel, "
        "ni adresse publique, ni nom de machine.",
    "opt_support_issue":
        "Ouvre une issue pré-remplie dans le dépôt qui doit la recevoir.",
    "opt_support_print":
        "Affiche l'URL de l'issue au lieu d'ouvrir un navigateur (utile en SSH).",
    "opt_support_engine":
        "Signale un défaut du moteur dsoxlab, quel que soit le lab actif.",
    "opt_support_catalog":
        "Signale un défaut du catalogue de labs plutôt que du moteur.",
    "issue_json_exclusif":
        "--json et --issue ne se combinent pas : l'un imprime un document, "
        "l'autre ouvre un navigateur.",
    "issue_cible_ambigue":
        "--engine et --catalog ne se combinent pas : choisissez le dépôt qui "
        "doit recevoir l'issue.",
    "issue_print_sans_issue":
        "--print n'a de sens qu'accompagné de --issue.",
    "issue_sans_destination":
        "Aucune adresse d'issues n'est connue pour ce catalogue. Déclarez "
        "repo.issues_url dans son meta.yml, ou passez --engine pour signaler "
        "un défaut de l'outil lui-même.",
    "issue_destination":
        "Issue destinée à {depot} ({cible}), adresse tirée {origine}.",
    "issue_cible_moteur":            "le moteur",
    "issue_cible_catalogue":         "ce catalogue",
    # L'article contracté appartient à la valeur, sans quoi la phrase composée
    # rend « tirée de le remote git ». Le français ne se recolle pas par
    # concaténation, et l'anglais n'a pas ce problème : les deux fichiers
    # n'ont donc pas à porter la même découpe.
    "issue_origine_paquet":          "des métadonnées du paquet",
    "issue_origine_contrat":         "de meta.yml : repo.issues_url",
    "issue_origine_remote":          "du remote git",
    "issue_repli_sans_journal":
        "L'URL était trop longue : les lignes de journal en ont été retirées. "
        "Collez-les à la main depuis le rapport ci-dessus si elles comptent.",
    "issue_repli_vide":
        "Le rapport ne tient pas dans une URL : le formulaire s'ouvre vide, et "
        "le rapport affiché ci-dessus est à coller à la main.",
    "issue_confirmer":               "Ouvrir une issue sur {depot} dans le navigateur ?",
    "issue_abandon":                 "Rien n'a été ouvert, et rien n'a été envoyé.",
    "issue_sans_navigateur":
        "Aucun navigateur n'a pu être ouvert : copiez l'URL ci-dessus.",
    "cmd_fullhelp_help":  "Affiche le guide complet de la plateforme (concepts, workflow, commandes).",
    "cmd_provision_help": "Provisionne l'infrastructure du lab (terraform apply sur le provider courant).",
    "cmd_destroy_help":   "Détruit l'infrastructure du lab (terraform destroy), machines restées hors du state comprises.",
    # ── infra stop / pause / start : sans détruire (issue #405) ──────────────
    "cmd_infra_stop_help":
        "Arrête proprement les machines du catalogue, sans les détruire : disques gardés, mémoire rendue.",
    "cmd_infra_pause_help":
        "Gèle les machines du catalogue : le CPU est rendu, la mémoire reste occupée.",
    "cmd_infra_start_help":
        "Relance les machines arrêtées du catalogue, et reprend celles qui sont gelées.",
    "opt_alim_host":
        "Ne vise que cette machine (un nom de infra.hosts). Répétable.",
    "opt_alim_force":
        "Coupe l'alimentation d'une machine qui ne s'est pas arrêtée dans le délai. Ne supprime rien.",
    "opt_alim_timeout":
        "Délai accordé à l'arrêt propre, en secondes.",
    "alim_provider_non_pris_en_charge":
        "Le provider {provider} n'a pas d'hyperviseur local à piloter : arrêter, geler et relancer ne valent que pour kvm et incus.",
    "alim_hote_inconnu":
        "Hôte non déclaré dans ce catalogue : {hosts}. Hôtes déclarés : {declared}.",
    "alim_hyperviseur_injoignable":
        "L'hyperviseur {provider} ne répond pas, l'état des machines est inconnu : {cause}",
    "alim_aucune_machine":
        "Aucune machine de {repo} n'existe sur l'hyperviseur : rien à faire.",
    "alim_debut_stop":
        "Arrêt de {count} machine(s) {provider}…",
    "alim_debut_pause":
        "Gel de {count} machine(s) {provider}…",
    "alim_debut_start":
        "Démarrage de {count} machine(s) {provider}…",
    "alim_fait_stop":
        "{host} : arrêtée",
    "alim_fait_pause":
        "{host} : gelée",
    "alim_fait_start":
        "{host} : démarrée",
    "alim_deja_stop":
        "{host} : déjà arrêtée",
    "alim_deja_pause":
        "{host} : déjà gelée",
    "alim_deja_start":
        "{host} : déjà en marche",
    "alim_ignoree_pause":
        "{host} : ne tourne pas, rien à geler",
    "alim_coupee":
        "{host} : ne s'est pas arrêtée en {delai} s, alimentation coupée (disques intacts)",
    "alim_echec":
        "{host} : {cause}",
    "alim_echec_delai":
        "{host} : ne s'est pas arrêtée en {delai} s",
    "alim_conseil_force":
        "Pour couper l'alimentation de ces machines : dsoxlab infra stop --force. Les disques ne sont pas touchés.",
    "alim_conseil_stop":
        "Disques gardés. Pour relancer : dsoxlab infra start.",
    "alim_conseil_pause":
        "La mémoire reste occupée. Pour la rendre : dsoxlab infra stop. Pour reprendre : dsoxlab infra start.",
    "alim_conseil_start":
        "dsoxlab infra status dit quand elles répondent en SSH.",
    "opt_alim_all":
        "Vise toutes les machines du catalogue. Sans --all, il faut nommer au moins une machine avec --host.",
    "alim_cible_requise":
        "Quelles machines ? Nommez-les avec --host (répétable), ou visez-les toutes avec --all : dsoxlab infra {action} --all",
    "alim_cible_ambigue":
        "--host et --all s'excluent : nommez des machines, ou visez-les toutes, pas les deux.",
    # ── infra resources : les ressources du poste (issue #443) ──────────────
    "cmd_infra_resources_help":
        "Les machines et conteneurs que dsoxlab fait tourner sur ce poste, leur état et leur mémoire. Lecture seule.",
    "ressources_intro":
        "Ce que dsoxlab fait tourner sur ce poste, tous catalogues confondus.",
    "ressources_source_kvm": "Machines KVM",
    "ressources_source_incus": "Instances Incus",
    "ressources_source_docker": "Conteneurs des services",
    "ressources_source_absente": "Non installé sur ce poste.",
    "ressources_source_non_mesuree": "Non mesuré : {detail}",
    "ressources_source_vide": "Aucune ressource dsoxlab.",
    "ressources_raison_delai": "la commande n'a pas répondu à temps",
    "ressources_raison_code": "la commande a échoué (code {code})",
    "ressources_raison_illisible": "la réponse est illisible",
    "ressources_col_nom": "Ressource",
    "ressources_col_catalogue": "Catalogue",
    "ressources_col_etat": "État",
    "ressources_col_allouee": "Mémoire allouée",
    "ressources_col_occupee": "Mémoire occupée",
    "ressources_catalogue_inconnu": "inconnu",
    "ressources_etat_en_cours": "en cours",
    "ressources_etat_en_pause": "en pause",
    "ressources_etat_arrete": "arrêtée",
    "ressources_taille_gio": "{valeur} Gio",
    "ressources_taille_mio": "{valeur} Mio",
    "ressources_taille_kio": "{valeur} Kio",
    "ressources_non_mesure_court": "non mesurée",
    "ressources_titre_poste": "Mémoire du poste",
    "ressources_poste":
        "Totale : {total} · disponible : {disponible} · occupée par dsoxlab : {dsoxlab}",
    "ressources_cpu_charge":
        "CPU : {cpu} % · charge sur une minute : {charge} pour {coeurs} cœurs",
    "ressources_disque": "Disque {libelle} : {utilise} sur {total} ({pct} %)",
    "ressources_action_refusee": "Action refusée sur la ressource {ident}.",
    "ressources_action_introuvable": "La ressource {ident} n'existe plus : actualisez la liste.",
    "ressources_action_origine":
        "Impossible de retrouver le catalogue qui a provisionné {ident} : dsoxlab infra origin {ident} dit pourquoi.",
    "ressources_lecture_seule":
        "Cette commande n'arrête ni ne supprime rien. La fenêtre Ressources de l'espace de formation le fait, ressource par ressource ; en ligne de commande, `dsoxlab infra stop` et `dsoxlab destroy`, depuis le catalogue concerné.",

    # ── infra origin : d'ou vient une machine (issue #345) ────────────────────
    "cmd_infra_origin_help":
        "D'où vient une ressource provisionnée : quel catalogue, et depuis quel répertoire. Lecture seule.",
    "arg_infra_origin":
        "Nom ou UUID de la ressource (un domaine libvirt, une instance Incus). À omettre avec --all.",
    "opt_infra_origin_provider":
        "Ne regarder que ce provider (kvm, incus). Utile quand deux providers portent une machine de même nom.",
    "opt_infra_origin_all":
        "Toutes les ressources consignées sur cette machine, tous catalogues confondus.",
    "infra_origin_sans_cible":
        "Nommez une ressource, ou demandez-les toutes avec --all.",
    "infra_origin_rien_de_consigne":
        "Rien n'est consigné pour l'instant : aucun provision n'a tourné depuis que dsoxlab retient la provenance, ou tout a été détruit depuis.",
    "infra_origin_inconnue":
        "Aucune origine consignée pour « {resource} ».",
    "infra_origin_inconnue_suite":
        "Elle a pu être provisionnée avant que dsoxlab ne consigne la provenance, ou par autre chose. dsoxlab infra origin --all liste ce qui est connu.",
    "infra_origin_homonymes":
        "{count} ressources portent ce nom : ce ne sont pas les mêmes machines. --provider permet de trancher.",
    "provenance_titre":           "Origine : {resource}",
    "provenance_field_resource":  "[bold]Ressource :[/bold]      ",
    "provenance_field_provider":  "[bold]Provider :[/bold]       ",
    "provenance_field_catalog":   "[bold]Catalogue :[/bold]      ",
    "provenance_field_path":      "[bold]Dossier source :[/bold] ",
    "provenance_field_path_state": "[bold]État du chemin :[/bold]",
    "provenance_field_when":      "[bold]Provisionné le :[/bold] ",
    "provenance_field_project":   "[bold]Projet :[/bold]         ",
    "provenance_field_uuid":      "[bold]UUID :[/bold]           ",
    "provenance_field_state":     "[bold]Terraform :[/bold]      ",
    "provenance_field_source":    "[bold]Lu depuis :[/bold]      ",
    "provenance_path_present":    "présent",
    "provenance_path_absent":     "disparu (le chemin est celui du provisionnement, et il n'est jamais réécrit)",
    "provenance_source_index":    "l'index local",
    "provenance_source_ressource": "la ressource elle-même (aucun index local nécessaire)",
    "provenance_piste":
        "Un catalogue déclarant le même id se trouve en {path}. Rien ne prouve que ce soit le même clone.",
    "cmd_status_help":    "Vérifie la connectivité SSH des hôtes déclarés dans meta.yml, et nomme la cause quand l'un reste muet.",
    "cmd_ssh_help":       "Ouvre une session SSH interactive sur un hôte du lab.",
    "cmd_ssh_arg":        "Nom de l'hôte ou alias court (ex. : alma-rhcsa-1, ubuntu-lfcs-1)",

    # ── provision / destroy / status / ssh ────────────────────────────────────
    # ── résolution du provider ────────────────────────────────────────────────
    "provider_required":      "Cette commande a besoin d'un provider d'infrastructure, et ce dépôt en déclare plusieurs ({candidates}) sans qu'aucun ne soit actif.\nChoisis-en un :\n  dsoxlab use --provider {first}   (persisté)\n  DSOXLAB_PROVIDER={first} dsoxlab <commande>   (one-shot)",
    "provider_none_declared": "Aucun provider d'infrastructure déclaré dans meta.yml (infra.provider). Cette commande en exige un.",
    "section_unknown":
        "Section inconnue : « {name} ». Le catalogue serait vide.\n"
        "Sections des labs de ce catalogue : {sections}.\n"
        "Pour tout voir : dsoxlab use --reset",
    "level_unknown":
        "Aucun lab de la section « {section} » n'a le niveau « {name} ». Le catalogue serait vide.\n"
        "Niveaux de cette section : {levels}.\n"
        "Pour tout voir : dsoxlab use --reset",
    "provider_not_a_section": "'{name}' est un provider d'infrastructure, pas une section du catalogue.\nPour l'activer :\n  dsoxlab use --provider {name}",
    "provider_unknown":       "Provider '{name}' inconnu pour ce dépôt. Candidats : {candidates}",

    "provision_no_meta":   "Pas de meta.yml trouvé dans {root}. Es-tu dans un dépôt dsoxlab ?",
    "host_unknown":        "Host inconnu : '{fqdn}'. Connus : {known}.",
    "terraform_target":    "Cible Terraform : {hosts} ({count} ressources)",

    # ── barres de progression ────────────────────────────────────────────────
    "progress_collecting":     "Collecte des tests…",
    "progress_playbook_running": "Exécution de {playbook}…",
    "progress_tf_init":        "terraform init…",
    "progress_planning":       "Planification…",
    "progress_tests_running":  "Tests : {lab_id}",
    "progress_tests_done":     "Tests {lab_id} terminés",
    "progress_ansible_task":   "Tâche : {task}",
    "progress_playbook_done":  "{playbook} terminé",
    "progress_tf_init_done":   "terraform init terminé",
    "progress_action_done":    "{action} terminé",
    "progress_nothing_to_do":  "Rien à faire",
    "provision_starting":  "Provisionnement de l'infrastructure (provider : {provider})…",
    "provision_no_ssh_key": "Clé SSH du lab manquante : {path}\nSans elle, le keypair cloud serait vide et les VMs inaccessibles.\nLance d'abord : dsoxlab instructor bootstrap",
    "provision_done_cible":
        "Provisionnement terminé : {count} hôte(s) ciblé(s) sur {total} déclaré(s), "
        "prêt(s). Les autres n'ont pas été montés, donc pas vérifiés.",
    "provision_done":      "Provisionnement terminé : {count} hôte(s) prêt(s).",
    "provision_failed":    "Provisionnement échoué : {error}",
    "push_invite_saved": "Votre tentative est enregistrée sur cette machine.",
    "push_invite_where": "Pour la retrouver dans Mon apprentissage, sur le site :",
    "push_invite_cmd_login": "  dsoxlab login     # une fois, si nécessaire",
    "push_invite_cmd_push": "  dsoxlab push",
    "push_invite_dry_run": "Pour voir d'abord ce qui serait envoyé : dsoxlab push --dry-run",
    "push_invite_nothing_sent": "Aucun résultat n'est envoyé sans votre action.",
    "provision_autostart_refused":
        "Le démarrage avec l'hôte de {host} n'a pas pu être réglé : {error}\n"
        "La machine risque de redémarrer seule au prochain redémarrage de "
        "l'hôte. Vérifiez avec : virsh dominfo {host}",
    "provision_autostart_virsh_unreachable":
        "Le démarrage avec l'hôte des machines n'a pas pu être réglé, virsh n'a "
        "pas répondu : {error}\nElles risquent de redémarrer seules au prochain "
        "redémarrage de l'hôte. Vérifiez avec : virsh list --autostart",
    "provision_lease_refused":
        "Bail DHCP refusé pour {host} ({mac}) : {error}\n"
        "Sans lui, l'hôte n'obtiendra pas son IP et paraîtra plus tard "
        "injoignable.",
    "provision_provider_conflict": "Impossible de provisionner sur « {current} » : le provider « {others} » a encore une infra de lab active.\nincus et KVM partagent le nom de réseau et le subnet du lab, ils ne peuvent pas tourner en même temps.\nTermine ou détruis l'autre d'abord :\n  DSOXLAB_PROVIDER={other} dsoxlab destroy",
    "provision_waiting_ssh": "Attente que les hôtes soient joignables (SSH + cloud-init)…",
    "provision_waiting_ssh_host": "Attente de {host} (SSH + cloud-init), tentative {attempt}…",
    "provision_ssh_timeout": "Délai d'attente dépassé : {error}\nLa VM démarre peut-être encore : relance `dsoxlab run` dans un instant.\nSur une machine modeste, le démarrage simultané de plusieurs VMs sature le CPU et dépasse ce délai. Allonge-le :\n  DSOXLAB_HOST_READY_TIMEOUT=360 dsoxlab provision",
    "confirm_destroy":
        "Détruire toute l'infrastructure du provider {provider} ? "
        "Les données des VM seront perdues",
    "difficulty_beginner":     "débutant",
    "difficulty_intermediate": "intermédiaire",
    "difficulty_advanced":     "avancé",
    "update_available":
        "\n[dim]Une version plus récente de dsoxlab est disponible : "
        "{latest} (vous avez {current}).\n"
        "Mettez à jour avec : uv tool upgrade dsoxlab[/dim]",
    "destroy_host_not_isolated":
        "Attention : Terraform détruit aussi tout ce qui dépend de la cible. "
        "Le ciblage par hôte n'isole donc pas une VM des autres. Pour "
        "récupérer une machine inaccessible, préfère « dsoxlab destroy » "
        "puis « dsoxlab provision » : le parc entier est reconstruit à neuf.",
    "destroy_starting":    "Destruction de l'infrastructure (provider : {provider})…",
    "ssh_fragment_failed":  "Fragment SSH non écrit : {error}. La connexion par nom de machine ne fonctionnera pas.",
    "ssh_fragment_written": "Connexion directe activée : [bold]ssh <machine>[/bold] fonctionne désormais (fragment {path}).",
    "ssh_fragment_no_include": "Fragment SSH écrit dans {path}, mais votre ~/.ssh/config ne contient pas [bold]Include ~/.ssh/config.d/*.conf[/bold] : ajoutez cette ligne en tête de fichier, sinon il ne sera jamais lu.",
    "ssh_fragment_removed": "Fragment SSH de [bold]{repo}[/bold] retiré : il pointait des machines détruites.",
    "hosts_file_written": "Noms des machines écrits dans {path} : curl, ping et votre navigateur les résolvent aussi.",
    "hosts_file_failed": "Impossible d'écrire les noms des machines dans {path} ({error}) : seul ssh les résout. Relancez [bold]dsoxlab provision[/bold] depuis un terminal, où sudo pourra demander votre mot de passe.",
    "hosts_file_conflict": "[bold]{name}[/bold] figure déjà dans {path}, hors du bloc dsoxlab, avec une autre adresse. Cette ligne passe en premier et l'emporte : retirez-la.",
    "hosts_file_removed": "Noms des machines de [bold]{repo}[/bold] retirés de {path}.",
    "hosts_file_remove_failed": "Impossible de retirer les noms des machines de {path} ({error}) : retirez le bloc [bold]# BEGIN dsoxlab[/bold] à la main.",
    "destroy_done":        "Infrastructure détruite.",
    "opt_destroy_optional_hosts": "Ne retire que les hôtes optionnels (meta.yml : infra.optional_hosts) que des labs ont montés. Les hôtes communs du catalogue ne sont pas touchés.",
    "run_optional_hosts": "Ce lab utilise des hôtes optionnels qui ne tournent pas encore : {hosts}. Ils sont montés maintenant ; `clean` les garde, `dsoxlab destroy --optional-hosts` les retire.",
    "destroy_optional_and_host": "--optional-hosts et --host ne se combinent pas : la première nomme déjà les machines à retirer.",
    "destroy_optional_none": "Aucun hôte optionnel ne tourne : rien à retirer.",
    "confirm_destroy_optional": "Détruire les hôtes optionnels {hosts} ? Leurs données seront perdues ; les hôtes communs sont gardés",
    "destroy_optional_starting": "Retrait des hôtes optionnels : {hosts}…",
    "destroy_optional_done": "Hôtes optionnels retirés : {hosts}. Les hôtes communs tournent toujours.",
    "destroy_failed":      "Destruction échouée : {error}",
    "snapshot_purge_done":
        "{count} fichier(s) de recouvrement de snapshot retiré(s) avant la "
        "destruction : Terraform ne les connaît pas et les aurait laissés.",
    "snapshot_purge_failed":
        "Purge des snapshots impossible ({error}). Si cette infrastructure en "
        "portait, leurs fichiers de recouvrement resteront dans le pool de "
        "stockage après la destruction.",
    "status_no_hosts":     "Aucun hôte déclaré dans meta.yml.",
    "status_no_key":       "Clé SSH privée introuvable : {path}. Lance 'dsoxlab instructor bootstrap' d'abord.",
    "status_checking":     "Vérification de la connectivité SSH sur {count} hôte(s)…",
    "status_all_ok":       "Les {count} hôtes répondent en SSH+sudo.",
    "status_partial":      "Seulement {ok}/{total} hôtes répondent sur l'infrastructure {provider}.",
    "status_via_bastion":  "Connexion via bastion {bastion} (subnet privé)…",

    # ── status : machines restées, et pourquoi un hôte reste muet ─────────────
    "orphan_check_skipped":
        "Impossible de demander à l'hyperviseur quelles machines il porte "
        "({error}). Les machines laissées par un provisionnement échoué, s'il y "
        "en a, passent inaperçues.",
    "provision_orphan_domains":
        "Ces machines existent déjà côté hyperviseur mais sont absentes du state "
        "Terraform : {hosts}. Un provisionnement précédent a échoué après les "
        "avoir définies, donc Terraform ne les connaît pas, ne les détruit pas, "
        "et les recréer échouerait sur « domain already exists ».",
    "bridge_name_too_long":
        "infra.network « {network} » produit le pont « {bridge} » "
        "({length} caractères). Le noyau Linux en accepte {limit}, donc le "
        "réseau ne peut pas démarrer et chaque hôte échouerait sur « Numerical "
        "result out of range ».",
    "bridge_name_fix":
        "Avec ce provider, infra.network doit faire au plus {max_network} "
        "caractères : « {suggestion} » tiendrait déjà, mais un nom plus court se "
        "lit mieux. Le nom du pont est dérivé de celui du réseau, c'est pourquoi "
        "il n'apparaît nulle part dans ton fichier. Un « bridge_name » sous "
        "infra.providers.<provider> remplace cette dérivation.",
    "provision_orphan_fix":
        "Supprime-les, puis relance dsoxlab provision : {cmd}",
    "destroy_orphan_domains":
        "Terraform a détruit ce qu'il connaissait, mais ces machines sont "
        "toujours définies côté hyperviseur : {hosts}. Un provisionnement "
        "précédent les a définies sans jamais les inscrire au state.",
    "confirm_destroy_orphans":
        "Les retirer de l'hyperviseur ? L'opération est irréversible",
    "destroy_orphan_removed":
        "Retirées de l'hyperviseur : {hosts}",
    "destroy_orphan_kept":
        "Laissées en place. Retire-les toi-même, puis relance dsoxlab destroy : {cmd}",
    "destroy_orphan_failed":
        "Retrait impossible pour {host} : {error}",
    "status_hypervisor_unavailable":
        "L'hyperviseur n'a pas répondu ({error}) : le diagnostic ci-dessous ne "
        "reflète que ce que dit SSH, pas l'état des machines.",
    "status_provider_not_inspectable":
        "Le provider « {provider} » n'expose ici aucun état de machine "
        "interrogeable : le diagnostic ci-dessous ne reflète que ce que dit SSH.",
    "status_cause_domain_absent":
        "aucun domaine nommé « {host} » sur l'hyperviseur : le provisionnement "
        "n'a jamais créé cette machine. Lance : dsoxlab provision",
    "status_cause_domain_not_running":
        "le domaine « {domain} » existe et vaut « {state} » : le template le "
        "démarre au boot, il a donc été arrêté après coup (tueur de mémoire, "
        "crash qemu, arrêt manuel). Lance : sudo virsh start {domain}",
    "status_cause_domain_stopped":
        "le domaine « {domain} » existe et vaut « {state} » : il ne démarre pas "
        "avec l'hôte (infra.autostart n'est pas à true dans meta.yml), un "
        "redémarrage de l'hôte suffit donc à le laisser arrêté. Pour le "
        "démarrer : sudo virsh start {domain}",
    "status_cause_domain_no_lease":
        "le domaine « {domain} » tourne mais ne détient aucun bail DHCP : il "
        "boote encore, ou son réseau n'a pas abouti. Regarde-le démarrer : "
        "sudo virsh console {domain}",
    "status_cause_booting":
        "le domaine « {domain} » tourne et détient son adresse, mais SSH n'est "
        "pas encore ouvert : la machine démarre encore (au premier démarrage, "
        "cloud-init doit aussi finir). Attends une minute, puis relance "
        "dsoxlab infra status.",
    "status_cause_ssh_refused":
        "quelque chose répond en {ip} et refuse la connexion : la machine est "
        "debout, sshd n'écoute pas encore. Attends, puis relance dsoxlab infra status.",
    "status_cause_unreachable":
        "rien ne répond en {ip} : aucune machine ne porte cette adresse en ce "
        "moment. Une machine qui vient de démarrer ne l'a pas encore prise : "
        "attends une minute, puis relance dsoxlab infra status.",
    "status_cause_ssh_timeout":
        "{ip} ne répond pas dans le délai : les paquets sont jetés (pare-feu) ou "
        "la machine est figée.",
    "status_cause_ssh_denied":
        "{ip} répond mais refuse la clé : la machine est debout, et son compte "
        "ou sa clé SSH ne correspond pas à celle de ce dépôt.",
    "status_cause_unknown":
        "SSH a échoué pour une raison que ce diagnostic ne reconnaît pas : {reason}",
    "ssh_unknown_host":    "Hôte inconnu : {host}. Disponibles : {hosts}",
    "ssh_connecting":      "Connexion à {host} ({ip})…",
    "ssh_via_bastion":     "Connexion à {host} ({ip}) via bastion {bastion}…",

    # ── instructor (commandes formateur) ───────────────────────────────────────
    "cmd_instructor_help":            "Commandes formateur (clé SSH, vault, hosts, ssh-config). Pas pour les apprenants.",
    "cmd_instructor_bootstrap_help":  "Génère la clé SSH du lab (si absente) et vérifie que terraform/ansible-runner sont installés.",
    "bootstrap_key_exists":           "Clé SSH déjà présente : {path}",
    "bootstrap_not_a_lab_repo":
        "{root} n'est pas un dépôt de labs : aucun meta.yml à sa racine.\n"
        "Aucune clé n'a été générée : elle atterrirait dans un répertoire "
        "quelconque, hors de tout .gitignore.\n"
        "Place-toi dans le dépôt de labs, ou indique-le :\n"
        "  dsoxlab instructor bootstrap --lab-home /chemin/vers/le-depot",
    "bootstrap_generating_key":       "Génération clé SSH ed25519 : {path} (sans passphrase)…",
    "bootstrap_key_created":          "Clé SSH créée : {path}",
    "bootstrap_keygen_failed":        "ssh-keygen a échoué : {stderr}",
    "bootstrap_no_terraform":         "terraform absent du PATH. Installation : https://developer.hashicorp.com/terraform/install",
    "bootstrap_terraform_ok":         "terraform : OK",
    "bootstrap_no_ansible_runner":    "ansible-runner non installé. Relance : uv tool install --force --with ansible-runner dsoxlab",
    "bootstrap_ansible_runner_ok":    "ansible-runner : OK",

    # ── fullhelp contenu ──────────────────────────────────────────────────────
    "fullhelp_title":   "dsoxlab : DevSecOps XL Labs",
    "fullhelp_concept": """\
[bold]Qu'est-ce que dsoxlab ?[/bold]

dsoxlab transforme des [bold]exercices déclaratifs[/bold] en environnements
reproductibles, exécutables et vérifiables.

Un [bold]catalogue[/bold] est un dépôt qui déclare ce qu'il propose : un [cyan]meta.yml[/cyan] à la
racine pour la topologie, un [cyan]lab.yaml[/cyan] par lab pour ce dont ce lab a besoin.
Rien de spécifique à un domaine ne vit dans l'outil : le même moteur sert des
labs Linux, Ansible, Terraform ou Kubernetes, et tout autre catalogue qui
respecte le contrat.

Les labs sont organisés par [bold]section[/bold] et par [bold]niveau[/bold], que le catalogue nomme lui-même.

Chaque lab déclare :
  • une [bold]compétence observable[/bold] à acquérir,
  • un [bold]runtime[/bold] ([bold]shell[/bold] sur votre poste, ou une [bold]vm[/bold] provisionnée pour vous),
  • des [bold]tests automatiques[/bold] qui lisent l'état du système, pas les commandes tapées,
  • des [bold]indices[/bold] en cas de blocage (avec pénalité sur le score),
  • un [bold]lien[/bold] vers le guide qui l'accompagne.""",

    "fullhelp_workflow": """\
[bold]Workflow typique[/bold]

  1. [bold]dsoxlab list-labs[/bold]                   : parcourir les labs disponibles
  2. [bold]dsoxlab use linux/l1[/bold]                : se concentrer sur une section/un niveau
  3. [bold]dsoxlab show <id>[/bold]                   : lire les objectifs et le détail du lab
  4. [bold]dsoxlab run <id>[/bold]                    : démarrer l'environnement du lab
  5. Travailler dans l'environnement…
  6. [bold]dsoxlab hint <id>[/bold]                   : obtenir un indice (coûte des points)
  7. [bold]dsoxlab check <id>[/bold]                  : lancer les tests auto et obtenir son score
  8. [bold]dsoxlab reset <id>[/bold]                  : remettre à zéro et recommencer
  9. [bold]dsoxlab clean <id>[/bold]                  : détruire l'environnement une fois terminé""",

    "fullhelp_commands": """\
[bold]Référence des commandes[/bold]

  [cyan]use <section>[/cyan][dim]/[/dim][cyan]<niveau>[/cyan]  Définit le contexte actif (filtre list-labs et validate-structure).
                       Exemples : [bold]linux[/bold]  [bold]linux/l1[/bold]  [bold]ansible/l2[/bold]
    [dim]--lang <code>[/dim]        Définit aussi la langue d'affichage (en / fr).
    [dim]--reset / -r[/dim]         Efface le contexte actif (affiche de nouveau tous les labs).

  [cyan]list-labs[/cyan]            Liste les labs. Options :
    [dim]--section / -s[/dim]       Filtre par section : la [dim]section[/dim] de chaque lab.yaml.
    [dim]--level   / -l[/dim]       Filtre par niveau.
    [dim]--type    / -t[/dim]       Filtre par type : [bold]lab[/bold], [bold]challenge[/bold] ou [bold]capstone[/bold].
    [dim]--bloc    / -b[/dim]       Filtre par numéro de bloc.
    [dim]--all     / -a[/dim]       Ignore le contexte actif. Les filtres s'ajoutent au
                       contexte ; un résultat vide qui lui est dû le dit.
    [dim]--drafts[/dim]             Liste aussi les labs déclarés [bold]status: draft[/bold],
                       marqués comme tels. Masqués sinon.
    [dim]--long[/dim]               Toutes les colonnes, même sur un terminal étroit.
    [dim]--json[/dim]               Le catalogue, en document machine.

  [cyan]show <id>[/cyan]            Détail complet d'un lab (compétences, runtime, liens…).
    [dim]--json[/dim]               Le lab et l'état de son runtime, en document.

  [cyan]logs[/cyan]                   Liste ou consulte les diagnostics Ansible locaux.

  [cyan]config[/cyan]                 Gère les préférences locales (show, get, set, reset).

  [cyan]tui[/cyan]                  Ouvre le tableau de bord interactif des catalogues, labs et du compte.

  [cyan]start[/cyan] [dim][<id>][/dim]         Joue un lab de bout en bout. Annonce chaque étape avec la
                       commande unique qui la rejoue seule : contexte, prérequis,
                       infrastructure quand le lab en a besoin, puis la session.
                       Il raccourcit la frappe, jamais la compréhension : un échec
                       nomme l'étape qui a cassé et comment la rejouer seule.
    [dim]--target / -t[/dim]        Cible pour cette exécution, comme pour [bold]run[/bold].
                       [dim]<id>[/dim] est optionnel : sans lui, le lab que [bold]next[/bold] suggère.

  [cyan]run <id>[/cyan]             Démarre l'environnement du lab (un shell, ou une vm provisionnée).
                       Un lab brouillon se joue aussi, nommé par son identifiant,
                       avec une ligne qui dit que c'est un brouillon. Idem pour
                       check, submit et show.

  [cyan]resume[/cyan] [dim][<id>][/dim]       Retourne au dernier lab préparé sans rejouer sa préparation :
                       reconnexion seulement. Refuse, en disant pourquoi, si le
                       répertoire de travail, l'infrastructure ou le provider a changé.
    [dim]--immersive[/dim]          Rouvre l'espace Zellij.

  [cyan]course[/cyan] [dim][<id>][/dim]        Affiche tout le cours (README). Les sections, tirées du
                       course.yaml ou des titres, seulement sur demande.
    [dim]--section / -s[/dim]       Section à afficher : numéro ou identifiant.
    [dim]--next    / -n[/dim]       Section suivante.  [dim]--prev / -p[/dim] : précédente.
    [dim]--drafts[/dim]             Affiche le cours d'un lab brouillon. Refusé sinon.
    [dim]--json[/dim]               Le cours en document (Markdown, sections, position).
    [dim]--no-pager[/dim]           Sans pagination.
                       [dim]<id>[/dim] est optionnel si un lab est actif en session.

  [cyan]guide[/cyan] [dim][<id>][/dim]         Affiche l'URL du guide en ligne du lab.
                       Le cours vit sur le site du formateur, donc la page s'affiche
                       telle qu'elle est publiée. L'adresse est [bold]affichée[/bold],
                       pas ouverte : elle vient du catalogue, et c'est vous qui
                       décidez d'y aller.
    [dim]--open[/dim]               L'ouvrir dans un navigateur. Désactivé par défaut.
    [dim]--print[/dim]              Affiche l'URL. Conservé pour les scripts : c'est
                       ce que la commande fait par défaut.
                       [dim]<id>[/dim] est optionnel si un lab est actif en session.

  [cyan]challenge[/cyan] [dim][<id>][/dim]     Affiche la mission du challenge (challenge/README.md).
    [dim]--json[/dim]               L'énoncé en document (Markdown).
    [dim]--no-pager[/dim]           Tout afficher d'un bloc, sans pagination.
                       [dim]<id>[/dim] est optionnel si un lab est actif en session.

  [cyan]hint[/cyan] [dim][<id>][/dim]          Affiche le prochain indice.
                       Chaque indice [yellow]réduit le maximum[/yellow] de points atteignable.
                       [dim]<id>[/dim] est optionnel si un lab est actif en session.

  [cyan]check[/cyan] [dim][<id>][/dim]         Joue les tests, calcule le score, sauvegarde dans l'historique.
                       Score = part de tests réussis × (100 − coût des indices).
    [dim]--json[/dim]               Le résultat en document. Même code de retour.
                       [dim]<id>[/dim] est optionnel si un lab est actif en session.

  [cyan]submit[/cyan] [dim][<id>][/dim]        Soumission finale : joue les tests, sauvegarde le score, puis tapez [bold]exit[/bold] pour terminer la session.
                       À utiliser quand vous avez fini le lab.
                       Sur un lab qui déclare [bold]exam_passing_score[/bold], rend aussi un
                       [yellow]verdict reçu / recalé[/yellow] face à ce seuil.
                       [dim]<id>[/dim] est optionnel si un lab est actif en session.
  [cyan]progress[/cyan]             Résumé de progression par bloc (labs faits, score, challenge, capstone).
                       Les labs brouillons ne sont pas comptés, ici ni dans next.
    [dim]--json[/dim]               La même progression, en document.

  [cyan]next[/cyan]                 Recommande le prochain lab à compléter dans le contexte actif.
    [dim]--json[/dim]               La suggestion et ce qui reste, en document.
  [cyan]scores[/cyan]               Affiche l'historique des scores. Une colonne [bold]Verdict[/bold] apparaît
                       si le catalogue porte au moins un lab à seuil d'examen.
    [dim]--section / -s[/dim]       Filtre par section.
    [dim]--lab     / -l[/dim]       Filtre par lab.
    [dim]--top     / -n[/dim]       Limite le nombre de résultats.
    [dim]--json[/dim]               L'historique et chaque verdict d'examen, en document.
    [dim]--ui[/dim]                 Avec --lab : la vue filtrée qu'une interface lit (JSON).

  [cyan]export[/cyan]               Tous les résultats en document JSON, pour les relire ailleurs.
                       Contrairement à [bold]scores[/bold], qui est un affichage, il
                       n'est jamais tronqué, et chaque ligne porte le catalogue, le
                       type du lab et un verdict [bold]validated[/bold] explicite.
    [dim]--lab <id>[/dim]           La dernière tentative de ce lab seulement, même
                       document, [bold]count: 1[/bold]. Ce qu'attend un portail ou un
                       formateur.
    [dim]--out <fichier>[/dim]      L'écrire dans un fichier ; la sortie standard reste
                       vide. N'écrase jamais sans [bold]--force[/bold].

  [cyan]login[/cyan]                Se connecter au portail que ce catalogue déclare. Rien
                       ne part jamais sans lui, et rien ne part par lui non plus.
    [dim]--no-browser[/dim]         Pas de navigateur ici : afficher l'URL à ouvrir
                       ailleurs, puis recopier l'URL d'arrivée.

  [cyan]push[/cyan]                 Envoyer ses tentatives enregistrées vers son compte.
                       Fusionnées, jamais écrasées : le compte peut porter des
                       tentatives jouées sur une autre machine, qui sont gardées.
    [dim]--dry-run[/dim]            Dire ce qui partirait, et s'arrêter là.
                       Les tentatives d'un lab brouillon ne partent jamais, ni
                       à l'export.
    [dim]--history[/dim]            Montrer les derniers envois, gardés sur cette machine.

  [cyan]logout[/cyan]               Oublier la session locale de ce portail.
  [cyan]reset <id>[/cyan]           Nettoie et redémarre le lab depuis zéro
                       (avec confirmation : le travail en cours est perdu).
    [dim]--yes / -y[/dim]           Passe la confirmation.

  [cyan]clean <id>[/cyan]           Détruit les ressources de l'environnement (avec confirmation).
    [dim]--yes / -y[/dim]           Passe la confirmation.

  [cyan]validate-structure[/cyan]   Vérifie tous les fichiers lab.yaml et l'arborescence.
    [dim]--json[/dim]               Chaque anomalie avec la clé de sa règle, en document.
                       Même code de retour : 1 dès qu'un lab échoue.

  [cyan]doctor[/cyan]               Diagnostique l'environnement : toutes les étapes qui
                       manquent d'un coup, numérotées dans l'ordre où les faire,
                       chaque commande seule sur sa ligne, prête à coller. Un
                       composant dont ce dépôt n'a pas besoin reste facultatif
                       et ne s'affiche jamais en erreur.
    [dim]--fix[/dim]                Affiche le plan, puis le lance une fois confirmé : les
                       étapes sans sudo par dsoxlab, celles avec sudo par le
                       playbook du poste livré avec dsoxlab, joué une seule fois,
                       qui demande votre mot de passe une fois.
                       Chaque étape est revérifiée ; le premier échec arrête tout.
    [dim]--yes[/dim]                Lance le plan sans demander (nécessaire sans terminal).
    [dim]--clients[/dim]            Avec --fix, installe aussi Docker, Incus et Zellij facultatifs.
    [dim]--zellij[/dim]             Avec --fix, installe Zellij seul, pour dsoxlab tui : sans sudo,
                       rien d'autre n'est installé.
    [dim]--all[/dim]                Avec --fix, installe tous les composants pris en charge :
                       KVM, Docker, Incus, Terraform, Ansible et ses collections.
    [dim]-v[/dim]                   Chaque contrôle, et les mises en garde des lignes vertes.
    [dim]--json[/dim]               Le diagnostic en document, chaque contrôle portant
                       une clé et un état stables. Pas avec [bold]--fix[/bold].
    [dim]--strict[/dim]             Traduit le diagnostic en code de sortie, pour un script :
                       [bold]9[/bold] si un requis échoue, [bold]10[/bold] s'il n'a pas pu être
                       mesuré. Sans elle, doctor sort toujours en 0.

  [cyan]demo[/cyan]                 Installe un catalogue de démonstration et un premier lab
                       jouable immédiatement, sans rien cloner ni provisionner.
    [dim]--force[/dim]              Réinstalle par-dessus (perd la progression).

  [cyan]new catalog <id>[/cyan]     Crée un catalogue vide mais conforme : meta.yml,
                       labs/, ssh/, conftest.py, workflows de CI et de release,
                       pre-commit, gouvernance et ses propres tests. Il passe
                       [cyan]validate-structure[/cyan] sans retouche.
    [dim]--in <dir>[/dim]           Où le créer. Défaut : le répertoire courant.
    [dim]--github <owner>[/dim]     Propriétaire GitHub du dépôt <owner>/<id>, écrit dans
                       les cinq badges du README (CI, Scorecard, Plumber,
                       SLSA 3, licence) et les commandes de RELEASING. Sans
                       elle, ils portent [bold]<owner>[/bold], à remplacer.
  [cyan]new lab <id>[/cyan]         Crée un lab conforme, découvert dès le prochain
                       [cyan]list-labs[/cyan]. Son test [bold]échoue[/bold] tant qu'il n'est pas
                       écrit : un squelette vert d'emblée apprendrait à noter
                       sans rien vérifier.
    [dim]--runtime <type>[/dim]     [bold]shell[/bold] (atelier local) ou [bold]vm[/bold] (machine dédiée).

  [cyan]catalog list[/cyan]         Les catalogues connus, et ceux qui sont installés.
    [dim]--drafts[/dim]             Liste aussi les catalogues que le manifeste marque en
                       brouillon. Masqués sinon ; catalog add <url> les installe.
    [dim]--json[/dim]               Document machine plutôt que tableaux.
  [cyan]catalog add <id|url>[/cyan] Installe un catalogue et le rend actif. L'identifiant
                       vient du manifeste packagé ; une URL git quelconque est
                       acceptée aussi, le manifeste ne restreint rien.
    [dim]--force[/dim]              Réinstalle par-dessus (perd la progression).
  [cyan]catalog use <id>[/cyan]     Choisit le catalogue actif, celui qu'on utilise sans
                       avoir à se placer dans son répertoire.
  [cyan]catalog update [id][/cyan]  Met à jour un catalogue installé, ou tous.
  [cyan]catalog remove <id>[/cyan]  Retire un catalogue installé.

  [cyan]provision[/cyan]            Monte l'infrastructure des labs vm (terraform apply).
                       Refuse de démarrer quand des machines laissées par un
                       provisionnement échoué sont encore définies côté
                       hyperviseur, et nomme la commande qui les retire.
    [dim]--host <fqdn>[/dim]         Ne cible qu'une machine. Répétable.
    [dim]--bootstrap[/dim]           Rejoue le socle du catalogue ([dim]infra.bootstrap[/dim])
                       même s'il est déjà en place.
    [dim]--prune[/dim]               Détruit les machines que le state porte et que ce
                       meta.yml ne déclare pas. Sans elle, provision refuse
                       (code 12) et les nomme : un autre checkout s'en sert.

  [cyan]status [lab][/cyan]         Où en est le lab actif, ou celui qu'on nomme :
                       [bold]non commencé[/bold], [bold]prêt[/bold], [bold]en cours[/bold], [bold]tenté[/bold],
                       [bold]validé[/bold], ou [bold]dégradé[/bold] quand un service déclaré ne
                       tourne plus. Prêt et en cours
                       se distinguent par le contenu du répertoire de travail,
                       comparé à ce que [cyan]run[/cyan] y avait posé.
                       Validé veut dire qu'une tentative a réussi tous ses
                       contrôles, ou le seuil d'une épreuve ; tenté, qu'une
                       note existe sans cette réussite.
    [dim]--json[/dim]               L'état sous une clé stable, lisible sans traduire.

  [cyan]infra status[/cyan]         Vérifie la connectivité SSH des hôtes déclarés, et dit
                       pourquoi l'un reste muet. Sur un provider dont l'état des
                       machines est interrogeable, l'hyperviseur est [bold]interrogé[/bold] :
                       un domaine absent, un domaine arrêté et un domaine qui
                       boote appellent trois gestes différents.
                       [dim]Portait le nom « status » jusqu'en 0.1.67.[/dim]
    [dim]--json[/dim]               La joignabilité des hôtes, en document.

  [cyan]infra resources[/cyan]      Les machines et conteneurs que dsoxlab fait tourner sur ce
                       poste, tous catalogues confondus : état (en cours, en pause,
                       arrêtée), mémoire allouée et occupée, et mémoire du poste.
                       Lecture seule, et sans catalogue. Une source qui ne répond
                       pas se dit « non mesurée », jamais vide.
    [dim]--json[/dim]               La même chose, en document.

  [cyan]infra origin <res>[/cyan]   D'où vient une ressource provisionnée : quel catalogue, et
                       depuis quel répertoire. Lecture seule, et sans catalogue :
                       elle répond de n'importe où, ce qui est tout l'objet
                       devant un `virsh list --all`. Le chemin est celui DU
                       provisionnement et n'est jamais réécrit ; son état
                       courant s'affiche à côté.
    [dim]--all[/dim]                Tout ce qui est consigné sur cette machine, tous catalogues.
    [dim]--provider[/dim]           Restreint à kvm ou incus, quand un nom existe des deux côtés.
    [dim]--json[/dim]               La même chose, en document.

  [cyan]infra stop[/cyan]           Arrête proprement les machines du catalogue, sans les
                       détruire : disques gardés, mémoire rendue. Seuls les
                       hôtes que ce meta.yml déclare sont visés (kvm, incus).
    [dim]--host <nom>[/dim]          Cette machine (FQDN ou nom court). Répétable.
    [dim]--all[/dim]                Toutes les machines du catalogue. L'un des deux est requis.
    [dim]--timeout <s>[/dim]         Délai accordé à l'arrêt propre (120 s).
    [dim]--force[/dim]              Coupe l'alimentation d'une machine encore en marche
                       après le délai. Ne supprime rien.
  [cyan]infra pause[/cyan]          Gèle les machines : le CPU est rendu, [bold]pas[/bold] la mémoire.
  [cyan]infra start[/cyan]          Relance les machines arrêtées et reprend les gelées.
                       infra status dit ensuite quand elles répondent en SSH.
                       pause et start prennent aussi --host ou --all.

  [cyan]ssh <hote>[/cyan]           Ouvre une session interactive sur un hôte du lab.

  [cyan]vm create <nom>[/cyan]      Une VM en une commande, sans meta.yml : dsoxlab écrit
                       lui-même la stack d'un seul hôte, choisit un sous-réseau
                       libre, crée la clé, puis provisionne. Rend la main quand
                       la VM répond en SSH.
    [dim]--distro[/dim]             ubuntu24 par défaut ; alma10, debian13, ubuntu26…
    [dim]--ram --cpu --disk[/dim]   Taille : 2048 Mo, 2 vCPU, 20 Go par défaut.
    [dim]--extra-disk[/dim]         Un second disque vide (/dev/vdb), en Go.
    [dim]--provider[/dim]           kvm ou incus ; kvm s'il est là, sinon incus.
  [cyan]vm ssh <nom>[/cyan]         Ouvre une session sur la VM.
  [cyan]vm list[/cyan]              Les VM créées ainsi, avec leur taille et leur adresse.
  [cyan]vm destroy <nom>[/cyan]     Détruit la VM, puis efface ses fichiers : rien ne reste.

  [cyan]destroy[/cyan]              Détruit l'infrastructure des labs vm (terraform destroy),
                       puis retire, après confirmation, les machines qu'un
                       provisionnement échoué a laissées hors du state
                       Terraform. Sort en code non nul s'il en reste une.
    [dim]--yes[/dim]                 Ne demande pas confirmation, machines orphelines comprises.
    [dim]--optional-hosts[/dim]      Ne retire que les hôtes optionnels montés par des labs ;
                       les hôtes communs restent. `clean` ne les retire jamais.

  [cyan]completion install[/cyan]   Installe l'auto-complétion du shell (bash, zsh).
                       Rechargez ensuite votre shell : [bold]exec $SHELL[/bold]
  [cyan]completion show[/cyan]      Imprime le script sur la sortie standard, sans rien écrire.
    [dim]--shell <nom>[/dim]       zsh, bash ou fish. Par défaut, le shell courant.

  [cyan]install[/cyan]              [bold]Déprécié[/bold] depuis 0.1.62, retiré en 0.3.0.
                       Fait ce que fait [bold]completion install[/bold], et le signale.

  [cyan]support[/cyan]              Rapport de diagnostic à coller dans une issue :
                       versions, outils, catalogue, dernières traces. Anonymisé
                       par défaut (ni chemin personnel, ni adresse publique).
    [dim]--json[/dim]               Le même contenu, en document machine.
    [dim]--log-lines <n>[/dim]      Nombre de lignes de journal jointes (0 pour aucune).
    [dim]--issue[/dim]              Ouvre une issue pré-remplie dans le dépôt qui doit
                         la recevoir : le catalogue de labs dès qu'on se trouve
                         dans l'un d'eux, le moteur sinon.
    [dim]--engine[/dim]             Force le dépôt du moteur.
    [dim]--catalog[/dim]            Force le catalogue de labs.
    [dim]--print[/dim]              Affiche l'URL au lieu d'ouvrir un navigateur.
    [dim]--yes[/dim] [dim]/[/dim] [dim]-y[/dim]           Ouvre sans demander confirmation.

  [cyan]fullhelp[/cyan]             Ce guide.

[bold]Options globales[/bold] [dim](avant la commande)[/dim]

  [dim]--verbose / -v[/dim]       Dit ce que fait le moteur, sur la sortie d'erreur.
                       Répétable : [bold]-v[/bold] pour les informations,
                       [bold]-vv[/bold] pour le détail complet.
  [dim]--debug[/dim]              Équivaut à [bold]-vv[/bold].
  [dim]--version[/dim]            Affiche la version et quitte.

  Le journal complet est de toute façon écrit dans
  [bold]~/.local/state/dsoxlab/dsoxlab.log[/bold], sans avoir à repasser la commande.
  Il ne va jamais sur la sortie standard : [bold]--json[/bold] reste lisible par
  un programme, même en mode verbeux.""",

    "fullhelp_machine": """\
[bold]Sortie machine[/bold]

  [bold]--json[/bold] transforme une commande en un document destiné à un programme :
  extension d'éditeur, tableau de bord, script de suivi. Dix commandes la prennent :
  [bold]list-labs[/bold], [bold]show[/bold], [bold]progress[/bold], [bold]next[/bold], [bold]scores[/bold], [bold]check[/bold], [bold]status[/bold],
  [bold]doctor[/bold], [bold]validate-structure[/bold] et [bold]support[/bold].

  La sortie standard ne porte alors que le document, et [bold]rien d'autre[/bold]. Les
  messages d'ambiance, les astuces et l'avis de mise à jour partent tous sur la
  sortie d'erreur : un tube reçoit du JSON propre.

  Chaque document porte un numéro de [bold]schema[/bold]. Un champ ajouté le laisse tel
  quel ; un champ qui change de sens l'incrémente.

  Un verdict se lit dans une [bold]clé[/bold] stable et un [bold]état[/bold] en jeton, jamais dans le
  libellé traduit posé à côté : aucune intégration ne doit avoir à analyser du
  français ou de l'anglais pour savoir si c'est vert ou rouge.

  [bold]--json[/bold] change la forme de la sortie, jamais le verdict ni le code de
  retour. Sur une erreur dure (lab inconnu, meta.yml illisible), la sortie
  standard reste vide, la cause part sur la sortie d'erreur, et le code ne bouge pas.

  Champ par champ : [bold]docs/machine-output.fr.md[/bold].""",

    "fullhelp_runtimes": """\
[bold]Runtimes[/bold]

  [bold]shell[/bold]    Exercices simples dans le shell courant, aucune VM nécessaire.
  [bold]vm[/bold]       Machine complète, requise pour la persistance, les services, le stockage.
           Quel backend la sert (KVM/libvirt, Incus, Outscale) est déclaré par le
           catalogue dans [bold]meta.yml: infra.provider[/bold], pas par le lab.

Utilisez [bold]dsoxlab doctor[/bold] pour vérifier ce qui est disponible sur votre machine.""",

    "fullhelp_language": """\
[bold]Langue[/bold]

Les titres et descriptions des labs peuvent s'afficher dans plusieurs langues.

  [bold]Priorité :[/bold] variable DSOXLAB_LANG  >  fichier de contexte  >  LANG système  >  en

  Fixer de façon permanente :  [bold]dsoxlab use linux --lang fr[/bold]
  Fixer pour un appel :        [bold]DSOXLAB_LANG=fr dsoxlab list-labs[/bold]""",

    "fullhelp_update": """\
[bold]Mises à jour[/bold]

dsoxlab regarde une fois par jour si une version plus récente existe sur
PyPI, et le signale en fin de commande. La vérification ne bloque rien :
hors ligne, elle se tait.

  Mettre à jour :   [bold]uv tool upgrade dsoxlab[/bold]
  Désactiver :      [bold]DSOXLAB_NO_UPDATE_CHECK=1[/bold]""",

    "fullhelp_scoring": """\
[bold]Scoring[/bold]

  Le score démarre à [green]100 pts[/green].
  Chaque indice utilisé coûte des points (défini par lab dans [dim]hints.yaml[/dim]).
  [bold]dsoxlab check[/bold] calcule le score final et le sauvegarde.
  [bold]dsoxlab scores[/bold] affiche votre historique.
  [bold]dsoxlab export[/bold] écrit tous les résultats en un document JSON, sans
  limite et avec un verdict explicite par lab, pour les relire ailleurs.""",

    # ── install ───────────────────────────────────────────────────────────────────
    "install_wrapper":              "Wrapper installé : {path}  →  {source}",
    "install_wrapper_deja":
        "Un lanceur mène déjà à ce binaire ({path}) : il vient probablement de « uv tool install » ou de pipx. On n'y touche pas, l'écraser ne ferait que défaire ce que leur prochaine mise à jour remettra.",
    "install_completion":           "Script de complétion : {path}",
    "install_rc":                   "Config shell mise à jour : {path}. Rechargez avec : exec $SHELL",
    "install_completion_unsupported": "Auto-complétion non supportée pour le shell : {shell} (bash et zsh uniquement).",
    "install_reload":               "Rechargez votre shell pour activer les changements : [bold]exec $SHELL[/bold]",

    # ── use ───────────────────────────────────────────────────────────────────
    "context_set":      "Contexte actif : [bold]{label}[/bold]",
    "context_set_info": "Les commandes list-labs et validate-structure utilisent maintenant ce filtre par défaut.",
    "context_lang_set": "Langue définie : [bold]{lang}[/bold]. Les titres et descriptions des labs seront affichés dans cette langue.",
    "context_target_set": "Cible par défaut : [bold]{target}[/bold]. 'dsoxlab run' l'utilisera sauf si --target est spécifié.",
    "context_provider_set": "Provider actif : [bold]{provider}[/bold]",
    "meta_read_failed": "Lecture du meta.yml impossible : {error}",
    "context_cleared":  "Contexte réinitialisé : tous les labs sont maintenant visibles.",
    "context_active":   "Contexte actif : [bold]{label}[/bold]. Utilisez [bold]dsoxlab use --reset[/bold] pour tout voir.",

    # ── show ──────────────────────────────────────────────────────────────────
    "runtime_unavailable": "runtime indisponible",

    # ── run ───────────────────────────────────────────────────────────────────
    "services_docker_absent": "Ce lab a besoin d'un service conteneurisé, mais Docker est injoignable. Démarrez Docker, puis relancez la commande.",
    "service_pulling": "Tirage de l'image {image}… (première fois, cela peut être long)",
    "service_pull_echec": "le tirage de l'image {image} a échoué : {detail}",
    "service_starting":   "Démarrage du service [bold]{name}[/bold] ({image})…",
    "service_ready":      "Service [bold]{name}[/bold] prêt.",
    "service_failed":     "Le service [bold]{name}[/bold] n'a pas pu démarrer : {detail}",
    "service_stopped":    "Service [bold]{name}[/bold] arrêté.",
    "lab_starting":       "Démarrage du lab [bold]{lab_id}[/bold] (runtime: {runtime})…",
    "lab_ready":          "Lab {lab_id} prêt. Vous êtes dans [bold]{workdir}/[/bold], votre répertoire de travail isolé.",
    "lab_ready_local":    "Lab {lab_id} prêt. Vous êtes sur [bold]votre poste[/bold], à la racine du dépôt.",
    "lab_ready_target":   "Lab {lab_id} prêt. Vous êtes connecté à [bold]{host}[/bold].",
    "lab_subshell_tip":   "Tapez [bold]dsoxlab check[/bold] pour valider votre travail, ou [bold]exit[/bold] pour quitter la session.",
    "lab_welcome_title":  "Comment fonctionne ce lab",
    "lab_welcome_course": "Les exercices guidés du cours.",
    "lab_welcome_challenge": "La mission : ce qu'il faut produire.",
    "lab_welcome_check":  "Lance les tests. [bold]Le score est enregistré.[/bold]",
    "lab_welcome_submit": "Soumission finale : [bold]enregistre[/bold], puis quitte.",
    "lab_welcome_hint":   "Révèle l'indice suivant, [red]contre des points[/red].",
    "lab_welcome_session_local": "Vous êtes sur [bold]votre poste[/bold], à la racine du dépôt : c'est d'ici que vous écrivez votre code et lancez vos commandes vers les hôtes du lab.",
    "lab_welcome_exit":   "[bold]exit[/bold] quitte la session à tout moment, sans rien enregistrer.",
    "lab_welcome_session_target": "Vous allez être connecté à [bold]{host}[/bold] : travaillez-y comme sur une machine réelle.",
    "lab_welcome_commands_here": "dsoxlab n'y existe pas : les commandes ci-dessous se lancent depuis [bold]votre poste[/bold], après [bold]exit[/bold] ou dans un second terminal.",
    "lab_welcome_labdir":  "Le lab vit dans [bold]{labdir}/[/bold] : les chemins de la mission sont relatifs à ce répertoire.",
    "lab_welcome_local_ssh": "La machine du lab est [bold]{host}[/bold] : connectez-vous avec [bold]dsoxlab ssh {host}[/bold] quand le sujet le demande (un ssh direct échouerait, le nom n'est pas résolvable et la clé est propre au dépôt).",
    "lab_welcome_start_here": "Commencez par [bold]dsoxlab challenge[/bold] : la mission dit quels fichiers créer et ce qui sera vérifié.",
    "lab_session_ended":  "Session terminée pour [bold]{lab_id}[/bold]. Retour à votre répertoire d'origine.",
    "lab_session_ended_local": "Session terminée pour [bold]{lab_id}[/bold]. Votre travail est conservé : relancez [bold]dsoxlab check[/bold] quand vous voulez.",
    "no_active_lab":      "Aucun lab actif en session. Exécutez [bold]dsoxlab run <id>[/bold] d'abord, ou passez l'identifiant explicitement.",
    "course_missing":      "Aucun cours pour ce lab : README.md manque.",
    "course_tip":          "Challenge prêt : dsoxlab challenge {id}",
    "course_list_title":   "Cours disponibles",
    "course_list_col_id":  "Lab ID",
    "course_list_col_title": "Titre",
    "course_list_col_status": "Cours",
    "challenge_missing":   "Ce lab n’a pas d’énoncé : challenge/README.md manque.",
    "challenge_workdir":   "Répertoire de travail : {path}",

    # ── hint ──────────────────────────────────────────────────────────────────
    "check_validation_sans_note":
        "Ce lab défend un guide publié : ses tests mesurent des faits, pas "
        "vous. Rien n'est enregistré et aucune note n'est donnée : un test "
        "rouge signale un guide à rafraîchir.",
    "hint_sans_objet":
        "Pas d'indice ici : ce lab défend un guide publié plutôt que de vous "
        "apprendre quelque chose. Il n'y a rien à trouver, et rien à déduire.",
    "no_hints":       "Aucun indice disponible pour ce lab.",
    "all_hints_used": "Tous les indices ont été utilisés ({count}/{total}).",

    # ── check ─────────────────────────────────────────────────────────────────
    "validating":         "Validation de [bold]{lab_id}[/bold]…",
    "check_result_saved": "Résultat enregistré dans l'historique ({score}/{max_score} pts).",
    "check_tout_skippe":
        "Aucun des {total} tests collectés n'a tourné : ils ont tous skippé, "
        "donc rien n'a été mesuré. Ce n'est ni une réussite ni un échec, et "
        "aucune note n'a été enregistrée.",
    "check_tout_skippe_suite":
        "Un test skippe quand son lab n'est pas prêt : le répertoire de travail "
        "n'a pas été préparé, ou un service dont il a besoin ne tourne pas. "
        "Démarre-le d'abord : dsoxlab run {lab_id}",
    "all_tests_passed":   "Tous les tests sont passés.",
    "tests_failed":       "Des tests ont échoué.",
    "check_tip_submit":   "Score sauvegardé. Lancez [bold]dsoxlab submit[/bold] pour valider définitivement et terminer la session.",
    "submit_success":     "Soumission enregistrée : [green]{score}/{max_score} pts[/green]. Tous les tests sont passés.",
    "submit_partial":     "Soumission enregistrée : [yellow]{score}/{max_score} pts[/yellow] ({passed}/{total} tests réussis). Corrigez et soumettez à nouveau si besoin.",
    "submit_sans_mesure":
        "Aucun test n'a pu tourner, donc rien n'a été enregistré : une absence "
        "de mesure n'est pas une note de zéro. Lisez la sortie ci-dessus, puis "
        "soumettez à nouveau.",
    "submit_exit_cta":    "[bold green]\u2714 Tentative sauvegardée.[/bold green] Tapez [bold]exit[/bold] pour revenir à votre répertoire d'origine.",
    "submit_done":        "[bold green]\u2714 Tentative sauvegardée.[/bold green] Vous pouvez enchaîner avec [bold]dsoxlab run <lab>[/bold] ou libérer l'infra avec [bold]dsoxlab destroy[/bold].",
    # Pas de coche verte, et pas d'invitation à enchaîner : l'épreuve est
    # refusée, et le geste attendu est de corriger l'exigence, pas de passer
    # au lab suivant.
    "tui_reprise": "Reprise de l'espace de formation déjà ouvert.",
    "tui_session_remplacee": "La session précédente de l'espace de formation était fermée : une nouvelle s'ouvre.",
    "submit_done_sans_machine": "[bold green]\u2714 Tentative sauvegardée.[/bold green] Vous pouvez enchaîner avec [bold]dsoxlab run <lab>[/bold].",
    "submit_done_refus":  "Tentative enregistrée. Corrigez l'exigence ci-dessus, puis [bold]dsoxlab submit[/bold] à nouveau.",

    # ── reset ─────────────────────────────────────────────────────────────────
    "resetting": "Réinitialisation de [bold]{lab_id}[/bold]…",
    "lab_reset": "Lab réinitialisé.",
    # Hors terminal, `typer.confirm` répondait « Aborted » : deux mots sans
    # sujet et sans geste, alors que `--yes` est la réponse.
    "confirmation_sans_terminal":
        "Cette commande demande une confirmation, et il n'y a pas de terminal "
        "pour la donner. Relancez-la avec [bold]--yes[/bold] pour confirmer "
        "sans question.",

    # ── clean ─────────────────────────────────────────────────────────────────
    "confirm_clean": "Supprimer les ressources du lab {lab_id} ?",
    "confirm_reset": "Réinitialiser le lab {lab_id} ? Le travail en cours est perdu.",
    "cleaning":      "Nettoyage de [bold]{lab_id}[/bold]…",
    "check_lab_nettoye":
        "{lab_id} a été nettoyé : dsoxlab clean a remis la machine dans l'état "
        "dont les autres labs ont besoin, il n'y a donc plus de travail à "
        "noter. Relancez d'abord le lab : dsoxlab run {lab_id}",
    "clean_done":    "Nettoyage terminé.",

    # ── validate-structure ────────────────────────────────────────────────────
    "all_labs_valid":         "Tous les labs sont valides.",
    "labs_have_issues":       "Des labs ont des problèmes de structure ou de métadonnées.",
    "labs_have_issues_count": "{count} lab(s) sur {total} ont des problèmes de structure ou de métadonnées.",
    "opt_check_urls":
        "Vérifier aussi que chaque doc_url répond (sort sur le réseau).",
    "structure_issues_header": "\n[bold]Structure des labs :[/bold]",
    "content_issues_header":
        "\n[bold]Contenu :[/bold]",
    # Deux titres, parce que ce sont deux verdicts : le site a répondu et sa
    # réponse est mauvaise (défaut du lab), ou il n'a pas répondu du tout
    # (incident de réseau, qui ne fait pas échouer).
    "doc_url_issues_header":
        "\n[bold red]Guides qui répondent en erreur :[/bold red]",
    "doc_url_unreachable_ligne": "{lab} : {url} ({raison})",
    "doc_url_unreachable_header":
        "\n[bold yellow]Guides qu'on n'a pas pu vérifier normalement :[/bold yellow]",
    "doc_url_unreachable_note":
        "Non compté comme un échec : le réseau n'a pas répondu, la protection "
        "ou la limite de débit du site a arrêté la requête, ou la limite de "
        "l'exécution est atteinte. Rien de cela ne dit que le lab est fautif. "
        "Une page qui rend 404 est listée au-dessus, elle, et fait bien échouer "
        "le contrôle.",
    "checking_doc_urls":
        "Vérification des doc_url de {count} lab(s)…",
    "metadata_issues_header": "\n[bold red]Problèmes de métadonnées :[/bold red]",

    # ── validate-structure : ce que chaque validator a trouvé ────────────────
    # Les validators ne composent aucune phrase : ils portent une clé et ses
    # paramètres, et le texte se dit ici, dans la langue de l'auteur.
    "struct_missing_file": "Fichier manquant : {name}",
    "struct_missing_dir":  "Répertoire manquant : {name}/",
    "struct_vm_targets_empty":
        "runtime.type est 'vm' mais runtime.targets[] est vide. Déclare au "
        "moins une target, avec son name et son host.",
    "struct_default_unknown":
        "runtime.default='{default}' ne matche aucun runtime.targets[].name. "
        "Disponibles : {available}",
    "struct_session_unknown":
        "runtime.session='{session}' inconnu. Valeurs acceptées : 'target' "
        "(session SSH sur targets[].host, défaut) ou 'local' (sous-shell sur "
        "le poste, pour un lab piloté depuis le dépôt).",
    "struct_shell_workdir_empty":
        "runtime.type est 'shell' mais runtime.workdir est vide. Déclare le "
        "répertoire de travail (ex. workdir: challenge/work).",
    "struct_forbidden_cleanup_sh_vm":
        "cleanup.sh interdit pour runtime: vm. Utilise cleanup.yaml.",
    "struct_forbidden_cleanup_sh_shell":
        "cleanup.sh interdit pour runtime: shell. Déclare les fixtures dans "
        "lab.yaml.",
    "struct_forbidden_kvm_sh":
        "runtime/kvm.sh interdit. Utilise setup.yaml.",
    "struct_forbidden_incus_sh":
        "runtime/incus.sh interdit. Utilise setup.yaml.",
    "struct_forbidden_shell_sh":
        "runtime/shell.sh interdit. La préparation se déclare par "
        "runtime.workdir et runtime.fixtures.",
    "struct_forbidden_scenario":
        "scenario.md ne fait plus partie d'un lab : la situation et la mission "
        "vont toutes deux dans challenge/README.md (et README.fr.md).",
    "struct_forbidden_makefile":
        "Makefile interdit dans un lab : dsoxlab pilote tout.",

    "metadata_field_empty": "le champ '{field}' est vide",
    "metadata_list_empty":  "la liste '{field}' est vide",
    "metadata_doc_url_scheme": "URL invalide (schéma http/https attendu) : {url}",
    "metadata_lab_type_invalid":
        "Valeur invalide « {value} ». Attendu, l'une de : {expected}",
    "metadata_lecons_vide": (
        "Le critère `{criterion}` déclare une liste de leçons vide : retirez la "
        "clé, ou donnez-lui une à cinq URL."
    ),
    "metadata_lecons_trop": (
        "Le critère `{criterion}` liste {count} leçons ; {max} au plus sont acceptées."
    ),
    "metadata_lecon_url_invalide": (
        "Le critère `{criterion}` liste la leçon `{value}`, qui n'est pas une "
        "URL http(s)."
    ),
    "metadata_lecon_doublon": (
        "Le critère `{criterion}` liste deux fois la leçon `{value}`."
    ),
    "metadata_feedback_inconnu": (
        "feedback vaut `{value}` ; valeurs attendues : {expected}. Le moteur "
        "applique à la place le défaut du type de lab."
    ),
    "metadata_feedback_lab_guide": (
        "feedback vaut `{value}` sur un lab guidé : un lab enseigne, il montre "
        "le message entier d'un contrôle raté. Déclarez `feedback: full`, ou "
        "retirez la clé."
    ),
    "metadata_feedback_epreuve_ouverte": (
        "feedback vaut `full` sur un {lab_type} : un {lab_type} évalue, et le "
        "message entier donnerait la réponse. Déclarez `first-line` ou "
        "`verdict`, ou retirez la clé."
    ),
    "metadata_critere_id_invalide": (
        "criteria déclare l'id `{value}`, qui ne respecte pas "
        "[\\w.:\\[\\]-]{{1,128}} : lettres, chiffres et _ . : [ ] -, 128 "
        "caractères au plus."
    ),
    "metadata_critere_id_double": (
        "criteria déclare deux fois l'id `{value}` : un identifiant nomme un seul critère."
    ),
    "metadata_critere_sans_test": (
        "Le critère `{value}` ne liste aucun test : il ne serait jamais évalué."
    ),
    "metadata_critere_test_inconnu": (
        "Le critère `{criterion}` nomme `{value}`, et aucune fonction de test "
        "de ce nom n'existe dans challenge/tests/. Un test renommé viderait "
        "le critère en silence."
    ),
    "metadata_critere_test_partage": (
        "Le test `{value}` appartient à plusieurs critères ({criteria}) : un "
        "test ne prouve qu'un critère au plus."
    ),
    "metadata_blocking_check_inconnu": (
        "exam_blocking_checks nomme `{value}`, et aucun test de ce nom "
        "n'existe dans challenge/tests/test_functional.py. Un test renommé "
        "désarmerait l'exigence en silence."
    ),
    "metadata_blocking_sans_epreuve": (
        "exam_blocking_checks est déclaré sur un lab `{value}`, qui ne note "
        "personne. Seuls {expected} évaluent."
    ),
    "metadata_exam_score_invalid":
        "Valeur invalide « {value} ». Attendu : un pourcentage du barème du "
        "lab, entre 1 et 100 (omets le champ pour un lab qui n'est pas un examen).",
    "metadata_exam_score_sans_epreuve":
        "Un seuil de réussite de {score} % sur un lab_type « {value} », qui "
        "n'évalue pas. Les formes qui évaluent sont : {expected}. Déclare le "
        "lab en l'une d'elles, ou retire exam_passing_score.",

    "content_broken_links": "{count} lien(s) relatif(s) mort(s) : {links}",
    "content_solution_unreadable": "illisible : {error}",
    "content_solution_plaintext":
        "solution en clair : chiffre-la avec « ansible-vault encrypt », sinon "
        "git la garde pour toujours et le lab est gâché",
    "content_scoring_tasks_vs_tests":
        "{tasks} tâche(s) notée(s) pour {tests} test(s) : le score se calcule "
        "par test, donc le barème affiché ne correspond pas à la note obtenue",
    "content_scoring_points_mismatch":
        "les tâches totalisent {total} points, l'en-tête en annonce {announced}",
    "content_scoring_count_mismatch":
        "{count} tâche(s) notée(s), l'en-tête en annonce {announced}",
    "content_missing_english": "pas d'équivalent anglais ({name})",
    "content_target_host_unknown":
        "la target « {target} » vise l'hôte « {host} », absent de infra.hosts "
        "du meta.yml",
    # ── sécurité : ce qu'un catalogue ne peut pas faire faire au moteur ─────
    "portail_refuse":
        "learning.portal_url est inutilisable : {reason}. Un portail de remise "
        "se déclare en https, parce que le lien porte les résultats d'un "
        "apprenant",
    "securite_url_vide": "une URL vide",
    "securite_url_caractere":
        "un caractère de contrôle ({code}), qui n'a rien à faire dans une URL",
    "securite_url_illisible": "une URL que cet outil ne sait pas analyser",
    "securite_url_schema":
        "le schéma « {scheme} », hors des schémas acceptés ({allowed})",
    "securite_url_sans_hote": "aucun hôte",
    "securite_url_identifiants":
        "des identifiants avant l'hôte : l'œil lit le premier nom, le "
        "navigateur va au second",
    "cmd_guide_opt_open":
        "Ouvrir l'URL dans un navigateur. Désactivé par défaut : l'adresse "
        "vient du catalogue, et c'est vous qui décidez d'y aller",
    "url_refusee_inline": "refusée ({reason})",
    "url_refusee":
        "{field} a été refusée : {reason}",
    "url_refusee_suite":
        "Cette valeur vient du catalogue, que dsoxlab traite comme une entrée "
        "non fiable. Elle n'est ni affichée ni utilisée tant qu'elle n'est pas "
        "corrigée.",

    "content_prerequisite_unknown":
        "le prérequis « {prerequisite} » ne nomme aucun lab de ce catalogue",
    "content_prerequisite_self":
        "le prérequis « {lab} » est le lab lui-même",
    "content_transfer_invalid_id":
        "transfer_of « {value} » n'est pas un identifiant de lab (lettres, "
        "chiffres, « . », « _ » et « - », en commençant par une lettre ou un "
        "chiffre)",
    "content_transfer_unknown":
        "transfer_of « {target} » ne nomme aucun lab de ce catalogue",
    "content_transfer_self":
        "transfer_of « {lab} » est le lab lui-même",
    "content_transfer_chain":
        "transfer_of « {target} » est lui-même une variante de transfert de "
        "« {origin} » : visez le lab d'origine, une famille est un lab d'origine "
        "et ses variantes",
    "content_transfer_validation":
        "transfer_of relie « {lab} », dont le lab_type est validation : un lab "
        "de validation ne mesure personne, il n'entre pas dans une famille de "
        "transfert",
    "content_role_host_unknown":
        "le rôle « {role} » vise « {host} », absent de infra.hosts du meta.yml",
    # ── fixtures : le répertoire et la déclaration doivent coïncider ────────
    "content_fixture_missing":
        "fixture déclarée mais absente de fixtures/ : « {fixture} » ne sera "
        "jamais copiée",
    "content_fixture_undeclared":
        "« {fixture} » est dans fixtures/ mais n'est pas déclarée dans "
        "runtime.fixtures : elle ne sera pas copiée, et le répertoire de "
        "travail restera vide",
    "content_fixture_escapes":
        "« {fixture} » sort du workdir : un chemin de fixture est relatif à "
        "fixtures/, sans « .. » ni chemin absolu",

    "content_doc_url_no_scheme": "aucun schéma d'URL",
    "content_doc_url_scheme": "schéma inattendu : {scheme}",
    "content_doc_url_unreachable": "injoignable : {error}",
    "content_doc_url_status": "HTTP {code}",
    "content_doc_url_blocked": "bloqué par la protection du site (HTTP {code}), ce n'est pas un lien cassé",
    "content_doc_url_rate_limited": "limité par le site (HTTP {code}) après trois tentatives",
    "content_doc_url_head_refused": "le site refuse HEAD (HTTP 405) ; la page a répondu en GET",
    "content_doc_url_not_checked": "non vérifiée : la limite de {max} URL par exécution est atteinte",

    # ── champs du contrat que le moteur ne sait pas lire (models/) ───────────
    # Levées par la lecture d'un meta.yml, qui s'affiche. La CLI encadre ces
    # phrases du chemin du fichier ; elles n'ont donc pas à le porter.
    "contract_field_not_int":
        "'{field}' doit être un entier (reçu : {got}).",
    "contract_field_not_list":
        "'{field}' doit être une liste (reçu : {got}).",
    "contract_field_not_mapping":
        "'{field}' doit être un mapping (reçu : {got}).",
    "contract_field_not_mapping_list":
        "'{field}' doit être une liste de mappings (reçu : {got}).",
    "contract_root_not_mapping":
        "le document doit être un mapping YAML (reçu : {got}).",
    "contract_repo_required":
        "le champ 'repo.id' est requis (contrat dsoxlab).",
    "detail_labs_infra_seule":
        "aucun lab dans {root} : ce dépôt ne provisionne que de l'infrastructure.",
    "category_absente_avec_labs":
        "ce dépôt porte {labs} lab(s) mais ne déclare pas 'repo.category'. "
        "Chaque lab qui ne pose pas sa propre 'section' en héritera une vide, "
        "et restera introuvable par 'list-labs --section'.",
    "contract_provider_empty_list":
        "'infra.provider' est une liste vide. Déclare au moins un provider "
        "(ex. 'kvm').",
    "contract_provider_bad_type":
        "'infra.provider' doit être une string ou une liste de strings, "
        "pas {got}.",
    "contract_provider_not_declared":
        "DSOXLAB_PROVIDER='{provider}' n'est pas dans les providers déclarés "
        "par ce meta.yml : {candidates}",

    # ── version du contrat (schema_version) ───────────────────────────────────
    "contract_issues_header": "\n[bold red]Version du contrat :[/bold red]",
    "repo_fields_header": "\n[bold red]Le meta.yml de ce dépôt :[/bold red]",
    "schema_version_invalid":
        "'schema_version' doit être un entier YAML supérieur ou égal à 1, et au "
        "plus {supported}, la dernière version du contrat que ce dsoxlab lit "
        "(reçu : {got}). Sans ce champ, le fichier est lu en version 1.",
    "schema_version_too_new":
        "déclare schema_version {found}, au-delà de la version {supported}, la "
        "dernière que ce dsoxlab sait lire. Mets l'outil à jour : "
        "uv tool upgrade dsoxlab",
    "schema_version_meta_too_new":
        "Ce catalogue exige une version plus récente de dsoxlab. {path} déclare "
        "un contrat en schema_version {found}, alors que ce dsoxlab ne lit le "
        "contrat que jusqu'à la version {supported}. Mets l'outil à jour : "
        "uv tool upgrade dsoxlab",
    "schema_version_lab_skipped":
        "Lab écarté : {path} déclare un contrat en schema_version {found}, "
        "au-delà de la version {supported}, la dernière que ce dsoxlab sait "
        "lire. Le reste du catalogue est listé normalement. Mets l'outil à jour "
        "pour récupérer ce lab : uv tool upgrade dsoxlab",

    # ── doctor — libellés composants ─────────────────────────────────────────
    "check_python":   "Python",
    "check_pytest":   "pytest",
    "check_shell":    "ShellRuntime",
    "check_incus":    "incus",
    "check_kvm":      "virsh/KVM",
    "check_provider": "Provider d'infra",
    "check_terraform":    "Terraform",
    "check_tf_providers": "Providers Terraform",
    "check_ansible":      "ansible-playbook",
    "check_collections":  "Collections Ansible",
    "etape_git": 'Installer git',
    "etape_provider": 'Choisir le provider des machines',
    "etape_kvm": 'Installer libvirt et QEMU',
    "etape_libvirtd": 'Démarrer libvirt, maintenant et à chaque démarrage',
    "etape_groupes": "Donner à votre compte l'accès à l'hyperviseur, puis vous reconnecter",
    "etape_libvirt_pool": 'Créer le pool de disques de libvirt',
    "etape_efi": 'Installer le firmware EFI des machines',
    "etape_terraform": "Installer Terraform, depuis le dépôt officiel d'HashiCorp",
    "etape_ansible": 'Installer Ansible',
    "etape_collections": 'Installer les collections Ansible du catalogue',
    "etape_cle_ssh": 'Créer la clé SSH du catalogue',
    "etape_ssh_include": 'Faire lire à ssh les fragments de dsoxlab',
    "etape_incus": 'Installer Incus',
    "etape_docker": 'Installer Docker, depuis le dépôt officiel de Docker',
    "etape_labs": 'Récupérer un catalogue',
    "etape_reparer": 'Réparer : {label}',
    "doctor_entete_catalogue": 'catalogue {id}',
    "doctor_entete_labs": '{count} labs',
    "doctor_entete_labs_1": '1 lab',
    "doctor_entete_sans_catalogue": 'aucun catalogue ici',
    "doctor_entete_provider": 'provider {provider}',
    "doctor_entete_provider_a_confirmer": 'provider {provider} (à confirmer, étape {step})',
    "doctor_n_etapes": '{count} étapes manquent. Faites-les dans cet ordre.',
    "doctor_n_etapes_1": '1 étape manque.',
    "doctor_etape_apres": "(faire l'étape {step} d'abord)",
    "doctor_etape_reconnexion": 'Puis fermez votre session et rouvrez-la.',
    "doctor_a_savoir_titre": 'À savoir (aucune commande ne le corrige)',
    "doctor_a_savoir_une_machine": 'Montez seulement la machine du lab que vous jouez :',
    "doctor_non_mesure": '? Non mesuré : {label} ({detail}). Relancez dsoxlab doctor.',
    "doctor_deja_pret": 'Déjà prêt : {items}',
    "doctor_tout_pret": 'Tout est prêt. {count} contrôles requis passent.',
    "doctor_tout_pret_1": 'Tout est prêt. 1 contrôle requis passe.',
    "doctor_facultatif_installe": 'Facultatif ici, installé : {items}',
    "doctor_facultatif_conseil": '{label} : {detail}. Pour commencer : {hint}',
    "doctor_zellij_seul": 'Zellij seul, pour dsoxlab tui (sans sudo) : dsoxlab doctor --fix --zellij',
    "doctor_facultatif_absent": 'Facultatif ici : {items}. Les installer aussi : dsoxlab doctor --fix --clients',
    "doctor_mises_en_garde": '{count} mises en garde sur des lignes vertes : dsoxlab doctor -v',
    "doctor_mises_en_garde_1": '1 mise en garde sur une ligne verte : dsoxlab doctor -v',
    "doctor_tout_corriger": "Tout corriger d'un coup :",
    "detail_docker_groupe": "votre compte n'est pas dans le groupe docker, et le démon le refuse ({detail})",
    "check_groupes": 'Groupes kvm et libvirt',
    "check_efi": 'Firmware EFI',
    "check_cle_ssh": 'Clé SSH du catalogue',
    "check_ssh_include": 'Include de ~/.ssh/config',
    "detail_terraform_depasse": "Une version plus récente existe ({latest}). Elle n'est pas exigée.",
    "detail_collections_apres_ansible": '{count} collection(s) exigée(s) : contrôlées une fois Ansible installé',
    "detail_groupes_ok": 'votre compte peut parler à libvirt et ouvrir /dev/kvm',
    "detail_groupes_apres_kvm": 'groupes à rejoindre une fois libvirt installé : {groups}',
    "detail_groupes_reconnexion": 'vous êtes dans {groups}, mais cette session a été ouverte avant : déconnectez-vous puis reconnectez-vous',
    "detail_groupes_manquants": "votre compte n'est pas dans {groups} : libvirt le refuse sans sudo",
    "detail_efi_apres_kvm": 'contrôlé une fois libvirt installé',
    "detail_efi_absent": 'aucun firmware EFI sans Secure Boot trouvé : provision ne peut démarrer aucune machine',
    "detail_incus_sans_paquet": 'introuvable, et absent des dépôts de base de cette distribution',
    "detail_cle_ssh_absente": '{path} manque : provision ne peut poser aucune clé sur les machines',
    "detail_ssh_include_absent": '~/.ssh/config ne lit pas ~/.ssh/config.d/ : `ssh <machine>` échouera',
    "detail_pool_apres_kvm": 'pool « {pool} » contrôlé une fois libvirt installé',
    "check_libvirt_pool": "Pool libvirt",
    "check_iso_tool":     "genisoimage",
    "check_labs":     "Labs détectés",
    "check_lab_home": "LAB_HOME",
    "check_hw_virt":  "Virtualisation matérielle",
    "check_cpu_arch": "Architecture CPU",
    "check_resources": "Ressources RAM / disque",
    "check_bridge_name": "Nom du pont réseau",
    "detail_bridge_name_ok":
        "{bridge} ({length}/{limit} caractères)",
    "detail_bridge_name_absent":
        "ce provider ne crée aucune interface sur ce poste",
    "detail_bridge_name_too_long":
        "infra.network « {network} » produit « {bridge} », {length} caractères "
        "là où le noyau en accepte {limit} : le réseau ne peut pas démarrer, et "
        "l'échec n'apparaît qu'une fois l'image de base téléchargée",

    "detail_shell_always":   "toujours disponible",
    "check_incus_pool": "Pool Incus",
    "detail_incus_pool_absent":
        "le pool « {pool} » n'existe pas : incus n'a jamais été initialisé, "
        "et « provision » échouera",
    "detail_incus_pool_muet":
        "impossible de lister les pools incus : état inconnu",
    "detail_incus_missing":  "introuvable",
    "detail_incus_ok":       "client {version}, daemon ok",
    "detail_incus_daemon_down": "client {version}, daemon inactif",
    "detail_incus_no_group": "client {version}, user hors groupe incus (re-login requis)",
    "detail_incus_no_init":  "client {version}, daemon ok mais non initialisé",
    "detail_kvm_daemon_err": "virsh présent mais erreur (daemon arrêté ?)",
    "err_efi_loader_introuvable":
        "libvirt n'expose aucun firmware EFI utilisable sur cette machine. "
        "Installe le paquet OVMF (ex. apt install ovmf, dnf install edk2-ovmf), "
        "puis vérifie avec : virsh domcapabilities | grep -A3 '<loader'.",
    "detail_kvm_trop_ancien":
        "libvirt {trouve} : dsoxlab en demande {minimum} au minimum. En dessous, "
        "le firmware EFI choisi automatiquement ne survit pas à la relecture du "
        "provider Terraform, et provision échoue sur « Provider produced "
        "inconsistent result after apply » sans nommer la cause.",
    "detail_kvm_version_illisible":
        "version de libvirt illisible dans la réponse de virsh ({sortie}) : "
        "impossible de dire si elle est prise en charge.",
    "detail_tf_providers":
        "{providers} (épinglés par terraform init)",
    "detail_tf_providers_absents":
        "aucun provider épinglé : provision n'a pas encore tourné pour ce dépôt.",
    "detail_kvm_missing":    "virsh introuvable : provision ne peut créer aucune machine",
    "detail_pytest_missing": "introuvable",
    "detail_pytest_bundled": "embarqué avec dsoxlab",
    "detail_pytest_via":     "via {cmd}",
    "detail_provider_unresolved": "candidats déclarés : {candidates}, aucun choisi",
    "detail_provider_aucun_compatible":
        "candidats déclarés : {candidates}, aucun ne peut tourner sur ce poste "
        "sans virtualisation matérielle (voir « Virtualisation matérielle » "
        "ci-dessous). Les labs shell restent jouables.",
    # ── git et docker : deux outils que rien ne déclarait ───────────────────
    "check_git": "git",
    "check_docker": "Docker",
    "check_zellij": "Zellij",
    "etape_zellij": "Installer Zellij, la release contrôlée par sa somme SHA256",
    "detail_zellij_missing":
        "zellij est absent : « run --immersive » retombe sur la session ordinaire",
    "detail_zellij_muet":
        "zellij est présent mais ne répond pas : impossible de dire s'il marche",
    "detail_zellij_hors_path":
        "zellij est installé dans {dossier} mais ce dossier n'est pas dans votre PATH",
    "zellij_install_trop_gros": "le fichier téléchargé est plus gros que prévu",
    "zellij_install_archive_sans_binaire": "l'archive ne contient aucun binaire zellij",
    "zellij_install_systeme": "Zellij ne s'installe ici que sous Linux ({systeme}) : la release que télécharge dsoxlab est un binaire Linux. Installez Zellij selon ses propres instructions, https://zellij.dev/documentation/installation",
    "zellij_install_architecture":
        "aucune release de Zellij pour l'architecture {machine} : installez-le à la main",
    "zellij_install_echec": "installation de zellij impossible : {detail}",
    "zellij_install_somme":
        "somme SHA256 différente, rien n'est installé (attendue {attendue}, obtenue {obtenue})",
    "check_egress": "Accès sortant",
    "detail_egress_absent":
        "aucun miroir d'images n'est joignable ({hosts}) : le provisionnement "
        "téléchargera une image et cloud-init installera des paquets, les deux "
        "échoueront",
    "detail_egress_indetermine":
        "aucun template ne déclare d'image : impossible de conclure",
    "reason_egress_sans_vm":
        "L'accès sortant est informatif : ce dépôt ne provisionne aucune VM.",
    "detail_git_missing":
        "git est absent : « dsoxlab catalog add » clone un dépôt et ne peut "
        "pas fonctionner sans lui",
    "detail_git_muet":
        "git est présent mais ne répond pas : impossible de dire s'il "
        "fonctionne",
    "detail_docker_missing":
        "docker est absent : les labs qui déclarent runtime.services ne "
        "peuvent pas démarrer",
    "detail_docker_muet":
        "docker est présent mais ne répond pas : impossible de dire si le "
        "moteur fonctionne",
    "detail_docker_daemon":
        "le client docker répond mais pas le démon : vérifie qu'il est démarré "
        "et que ton compte peut lui parler",
    "reason_docker_no_services":
        "docker est informatif : aucun lab de ce dépôt ne déclare "
        "runtime.services.",

    "detail_terraform_missing":
        "introuvable : « provision » ne peut pas créer les machines",
    "detail_terraform_broken":
        "présent mais « terraform version » échoue : « provision » ne peut pas s'en servir",
    "detail_ansible_missing":
        "introuvable : « run » ne peut pas jouer le setup.yaml d'un lab vm "
        "(ansible-runner ne l'installe pas)",
    "detail_ansible_ok":     "présent",
    "detail_collections_aucune":
        "aucune hors ansible.builtin",
    "detail_collections_ok":
        "1 collection exigée, installée",
    "detail_collections_ok_n":
        "{count} collections exigées, toutes installées",
    "detail_collections_non_mesure":
        "ansible-galaxy n'a pas répondu : impossible de savoir ce qui est installé",
    "detail_collections_manquantes":
        "{names} manque. Le catalogue l'exige ({file})\u00a0; ansible-core ne "
        "fournit que ansible.builtin, et une collection n'est pas un paquet "
        "Python",
    "detail_collections_sans_git":
        "dsoxlab n'installe pas de collection depuis Galaxy\u00a0: le catalogue "
        "doit les déclarer dans requirements.yml en sources Git (type: git, "
        "commit exact), dépendances comprises",
    "detail_collections_manquantes_n":
        "{names} manquent. Le catalogue les exige ({file})\u00a0; ansible-core "
        "ne fournit que ansible.builtin, et une collection n'est pas un paquet "
        "Python",
    "detail_hw_virt_missing":
        "{device} est absent : pas de virtualisation matérielle, les labs vm "
        "ne peuvent pas tourner sur cette machine. Active VT-x/AMD-V dans le "
        "BIOS, ou la virtualisation imbriquée dans ton hyperviseur (machine "
        "éteinte).",
    "detail_hw_virt_nested_named":
        "{device} est absent et ce système tourne lui-même dans une machine "
        "virtuelle ({hypervisor}) : la virtualisation imbriquée n'est pas "
        "disponible, donc les labs vm ne peuvent pas tourner ici. Elle "
        "s'active sur l'hyperviseur HÔTE, cette machine éteinte : il n'y a "
        "rien à changer à l'intérieur.",
    "detail_hw_virt_nested":
        "{device} est absent et ce système tourne lui-même dans une machine "
        "virtuelle : la virtualisation imbriquée n'est pas disponible, donc "
        "les labs vm ne peuvent pas tourner ici. Elle s'active sur "
        "l'hyperviseur HÔTE, cette machine éteinte : il n'y a rien à changer "
        "à l'intérieur.",
    "detail_hw_virt_bare_metal":
        "{device} est absent sur une machine physique : la virtualisation "
        "matérielle est désactivée, donc les labs vm ne peuvent pas tourner "
        "ici. Active VT-x/AMD-V dans le BIOS ou le setup UEFI.",
    "detail_hw_virt_denied":
        "{device} existe mais cet utilisateur ne peut pas l'ouvrir : "
        "« provision » ne peut démarrer aucune VM (re-login requis après "
        "l'ajout au groupe kvm)",
    "detail_cpu_arch_mismatch":
        "cette machine est en {machine}, or les images {provider} packagées "
        "avec dsoxlab n'existent qu'en {archs} : les labs vm ne peuvent pas "
        "démarrer ici",
    "detail_cpu_arch_unknown":
        "architecture de la machine indéterminable",
    "detail_resources_ram":
        "RAM {avail} Mo libres / {need} Mo déclarés",
    "detail_resources_ram_unknown":
        "RAM : /proc/meminfo illisible, rien de mesuré",
    "explain_qemu_img_absent":
        "Cause connue : « qemu-img » manque, donc libvirt ne sait créer que des "
        "volumes bruts et tous les volumes qcow2 du plan échouent d'un coup. Sur "
        "Debian et Ubuntu il vit dans « qemu-utils », qui n'est qu'une "
        "*recommandation* de qemu-system-x86 : une installation faite avec "
        "--no-install-recommends l'écarte.",
    "explain_pool_full":
        "Cause connue : le pool de stockage libvirt est plein. Les disques qcow2 "
        "grandissent à l'usage, donc un pool qui suffisait hier peut manquer "
        "aujourd'hui. Regarde ce qu'il reste, puis libère de la place ou détruis "
        "une infrastructure de lab que tu n'utilises plus :",
    "detail_resources_disk":
        "pool {pool} {avail} Go libres / {need} Go déclarés (tailles nominales)",
    "detail_resources_disk_unknown":
        "pool {pool} : muet, espace disque non mesuré",
    "detail_resources_disk_unprobed":
        "disque : l'outil ne sait pas mesurer le pool de stockage {provider}",
    "detail_resources_join": " ; ",
    "detail_pool_missing":
        "le pool « {pool} » n'existe pas : « provision » échouera sur "
        "« Pool Not Found »",
    "detail_pool_inactive":
        "le pool « {pool} » est défini mais jamais démarré : « provision » "
        "échouera sur « storage pool is not active »",
    "detail_pool_unknown":
        "virsh n'a pas répondu : non vérifié, rien n'est prouvé ni dans un sens "
        "ni dans l'autre",
    "explain_apparmor_denied":
        "Cause connue : AppArmor refuse les disques des VM. virt-aa-helper ne "
        "sait pas résoudre un disque déclaré par référence de pool, donc aucun "
        "n'entre dans le profil du domaine. Pose l'autorisation, le droit « k » "
        "compris (sans lui : « Failed to lock byte 100 ») :",
    "explain_pool_not_found":
        "Cause connue : le pool de stockage libvirt n'existe pas. Une "
        "installation fraîche n'en déclare aucun. Crée-le :",
    "explain_pool_inactive":
        "Cause connue : le pool de stockage libvirt existe mais n'a jamais été "
        "démarré. Le définir ne suffit pas, rien ne peut y être écrit tant "
        "qu'il ne tourne pas. Démarre-le :",
    "explain_domain_exists":
        "Cause connue : un provisionnement précédent a échoué APRÈS avoir "
        "défini cette machine, qui n'est donc pas dans le state Terraform. "
        "« destroy » ne peut pas la voir. Retire-la à la main :",
    "detail_iso_tool_missing":
        "introuvable : incus fabrique le CD-ROM agent:config sur l'hôte, "
        "sans lui aucune VM ne démarre",
    "detail_unknown_error":  "erreur inconnue",
    "detail_labs_count":     "{count} labs",

    # ── doctor — pourquoi un composant est informatif ici ────────────────────
    "doctor_note_no_vm":
        "Aucun lab de ce dépôt n'utilise de VM : les hyperviseurs ci-dessus "
        "sont informatifs.",
    "doctor_note_other_providers":
        "Provider actif : {provider}. Les autres hyperviseurs sont informatifs.",
    "doctor_note_remote_provider":
        "Le provider {provider} tourne dans le cloud : aucun hyperviseur "
        "local n'est nécessaire.",
    "doctor_note_aucun_provider_compatible":
        "Les labs VM de ce dépôt ne peuvent pas tourner sur ce poste : il n'a "
        "pas de virtualisation matérielle, et le catalogue ne déclare aucun "
        "provider distant. Les labs shell restent jouables. Pour les labs VM, "
        "activez la virtualisation (voir ci-dessus) ou utilisez un autre poste.",

    "doctor_note_provider_unresolved":
        "Ce dépôt a des labs qui exigent une VM, et aucun provider n'est "
        "choisi. Choisissez-en un avec [bold]dsoxlab use --provider <nom>"
        "[/bold] : tant que ce n'est pas fait, aucun de ces labs ne tourne.",

    # ── doctor — remédiation ──────────────────────────────────────────────────
    "fix_nothing": "Aucune remédiation nécessaire.",
    "doctor_json_sans_fix":
        "--json et --fix ne vont pas ensemble : les commandes de remédiation "
        "écrivent sur la sortie standard, et le document en deviendrait "
        "illisible. Lancez `dsoxlab doctor --json` pour lire le diagnostic, "
        "puis `dsoxlab doctor --fix` pour agir dessus.",
    "opt_doctor_yes": 'Avec --fix : lancer le plan sans demander de confirmation',
    "opt_doctor_clients": 'Avec --fix : installer aussi les composants facultatifs (Docker, Incus, Zellij)',
    "opt_doctor_all": 'Avec --fix : installer tous les composants pris en charge (KVM, Docker, Incus, Zellij, Terraform, Ansible)',
    "opt_doctor_zellij": 'Avec --fix : installer Zellij seul (pour dsoxlab tui), sans sudo et sans aucun autre composant',
    "doctor_zellij_exclusif": '--zellij installe Zellij seul : ne le combinez pas avec --clients ou --all, qui le contiennent déjà.',
    "doctor_profil_sans_fix": '--clients, --all et --zellij choisissent seulement ce que --fix installe : ajoutez --fix.',
    "fix_plan_composants": 'Composants du playbook : {composants} (ce qui est déjà en place n\'est pas modifié)',
    "opt_doctor_verbose": 'Montrer chaque contrôle, et les mises en garde des lignes vertes',
    "fix_plan_titre": 'Plan : {count} étape(s). Chacune est revérifiée juste après ; arrêt au premier échec.',
    "fix_plan_sans_sudo": 'Sans sudo, lancées par dsoxlab :',
    "fix_plan_root": 'Avec sudo, par le playbook du poste (votre mot de passe sudo est demandé une fois) :',
    "fix_mot_de_passe_sudo": 'Mot de passe sudo (demandé une fois, jamais conservé) : ',
    "fix_plan_reconnexion": '(reconnexion nécessaire ensuite)',
    "fix_plan_manuelles": 'À faire vous-même (jamais lancé automatiquement) :',
    "fix_plan_a_savoir": 'Non traité : {label} (voir « À savoir »).',
    "fix_rien_a_lancer": 'Rien que --fix puisse lancer : les étapes restantes sont à faire vous-même (voir plus haut).',
    "fix_needs_yes": "Rien n'a été lancé : ce shell n'a pas de terminal pour confirmer le plan. Ajoutez --yes pour le lancer.",
    "fix_confirmer": 'Lancer ces {count} étape(s) ?',
    "fix_annule": "Rien n'a été lancé.",
    "fix_pas_d_ansible": "ansible-playbook n'est pas disponible : les étapes avec sudo sont affichées ci-dessous, à coller dans un terminal.",
    "fix_playbook": 'Playbook du poste : {path}',
    "fix_etape_ok": '{step}. {label} : fait, revérifié.',
    "fix_playbook_ko_etapes_ok": 'Le playbook du poste a échoué (code {code}), alors que chaque étape ci-dessus est en place : une autre de ses tâches a cassé. Sa sortie est au-dessus.',
    "fix_etape_ko": '{step}. {label} : échec (code {code}).',
    "fix_repli": "La commande a échoué (code {code}) : dsoxlab essaie le repli déclaré par le catalogue.",
    "fix_etape_non_verifiee": "{step}. {label} : la commande a réussi, mais le contrôle n'est toujours pas vert.",
    "fix_arret": 'Arrêt. Restent les étapes : {steps}. Corrigez la cause, puis relancez : dsoxlab doctor --fix',
    "fix_bloc_root": 'Collez ces étapes avec sudo dans un terminal, dans cet ordre :',
    "fix_reconnexion_finale": "Reconnectez-vous avant de relancer doctor : les groupes que vous venez de rejoindre ne valent qu'après une nouvelle session.",
    "fix_plan_ansible_d_abord": "Ansible est installé d'abord, sans sudo : uv tool install ansible-core",
    "fix_installe_ansible": "Installation d'Ansible d'abord (uv tool install ansible-core) : le playbook du poste en a besoin.",
    "fix_plan_reverifiees": "Revérifiés après le playbook (ils l'attendaient) :",
    "fix_attendue_ok": '{step}. {label} : contrôlé après le playbook, prêt.',
    "fix_attendue_ko": '{step}. {label} : manque encore après le playbook : lancez dsoxlab doctor pour savoir quoi faire.',
    "fix_needs_relogin":
        "{label} : corrigé, mais le changement ne prend effet qu'après une "
        "déconnexion puis une reconnexion. Cette ligne restera rouge d'ici "
        "là ; ce n'est pas un échec.",
    "fix_needs_reboot":
        "{label} : corrigé, mais le changement ne prend effet qu'après un "
        "redémarrage. Cette ligne restera rouge d'ici là ; ce n'est pas un "
        "échec.",
    "fix_rerun":   "Relancez [bold]dsoxlab doctor[/bold] pour vérifier.",

    # ── console — tableau des labs ────────────────────────────────────────────
    "no_labs_found":    "Aucun lab trouvé.",
    "table_labs_title": "Labs disponibles",
    "col_section":      "Section",
    "col_id":           "ID",
    "col_title":        "Titre",
    "col_level":        "Niveau",
    "col_runtime":      "Runtime",
    "col_duration":     "Durée",
    "col_skills":       "Compétences",
    "col_score":        "Score",
    "col_type":         "Type",
    "col_bloc":         "Bloc",

    # ── console — progress ──────────────────────────────────────────────────
    "progress_table_title":  "Progression par bloc",
    "col_bloc_num":          "Bloc",
    "col_bloc_done":         "Complétés",
    "col_bloc_avg":          "Score moyen",
    "col_challenge":         "Challenge",
    "col_capstone":          "Capstone",
    "progress_validated":    "[green]✔ validé[/green]",
    "progress_pending":      "[dim]-[/dim]",
    "progress_no_labs":      "Aucun lab trouvé pour ce contexte (utilisez [bold]dsoxlab use <section>[/bold] d’abord).",

    # ── console — next ─────────────────────────────────────────────────────
    "next_suggestion":   "Prochain recommandé : [bold cyan]{lab_id}[/bold cyan] ({title})",
    "next_all_done":     "[green]Tous les labs validés dans ce contexte ![/green] Lancez [bold]dsoxlab progress[/bold] pour un résumé.",
    "remediation_labs_aucun_catalogue":
        "dsoxlab demo, ou dsoxlab catalog add linux",
    "remediation_labs_illisibles":
        "dsoxlab list-labs nomme les fichiers fautifs",
    "labs_illisibles":
        "{count} fichier(s) lab.yaml sur {vus} n'ont pas pu être lus : ces labs "
        "sont invisibles pour toutes les commandes.",
    "labs_illisibles_suite":
        "Corrige le contrat de ces fichiers, puis relance. Le journal garde le "
        "détail : dsoxlab support",
    "catalogue_sans_lab":
        "Ce catalogue ne contient aucun lab ({path}). Vérifie qu'il déclare "
        "bien ses labs sous labs/.",
    "aucun_catalogue_actif":
        "Aucun catalogue actif. Essaie dsoxlab demo pour un premier lab, ou "
        "dsoxlab catalog add linux pour une formation complète.",
    "next_contexte_vide": "Aucun lab ne correspond au contexte actif « {label} », alors que le catalogue en contient.\nPour tout voir : dsoxlab use --reset",
    "next_catalogue_vide":
        "Ce catalogue ne contient aucun lab. Vérifie son installation : dsoxlab doctor",
    # ── console — détail lab ──────────────────────────────────────────────────
    "field_section":    "[bold]Section :[/bold]",
    "field_title":      "[bold]Titre :[/bold]",
    "field_level":      "[bold]Niveau :[/bold]",
    "field_runtime":    "[bold]Runtime :[/bold]",
    "field_duration":   "[bold]Durée :[/bold]",
    "field_difficulty": "[bold]Difficulté :[/bold]",
    "field_distros":    "[bold]Distros :[/bold]",
    "field_skills":     "[bold]Skills :[/bold]",
    "field_doc":        "[bold]Doc :[/bold]",
    "field_transfer_of": "[bold]Variante de transfert de :[/bold]",
    "field_publication": "[bold]Publication :[/bold]",
    "field_track":      "[bold]Parcours :[/bold]",
    "field_certifs":    "[bold]Certifs :[/bold]",
    "field_type":       "[bold]Type :[/bold]",
    "field_type_bloc":  "bloc {bloc}",
    "field_bloc":       "[bold]Bloc :[/bold]",
    "field_status":     "[bold]Statut :[/bold]",
    "field_validation": "[bold]Validation :[/bold]",
    "val_functional":   "fonctionnel",
    "val_security":     "sécurité",
    "val_persistence":  "persistance",

    # ── console — structure ───────────────────────────────────────────────────
    "tree_structure_title": "[bold]Validation de structure[/bold]",

    # ── console — doctor ──────────────────────────────────────────────────────
    "doctor_table_title":    "Requis pour ce dépôt",
    "doctor_optional_title": "Informatif : non requis ici",
    "doctor_choose_title": "Hyperviseurs : il en faut un, aucun n'est choisi",
    "doctor_choose_hint":
        "Ce dépôt a des labs qui exigent une VM. Choisissez un provider avec "
        "[bold]dsoxlab use --provider <nom>[/bold], puis relancez doctor : il "
        "ne diagnostiquera plus que celui-là. [bold]--fix[/bold] n'installe "
        "rien tant que le choix n'est pas fait, il en faut un et non les deux.",
    "doctor_optional_hint":
        "Ces composants ne bloquent rien dans ce dépôt : [bold]--fix[/bold] "
        "ne les traite pas. Installez-les seulement si vous voulez ce provider.",
    "col_component":      "Composant",
    "col_status":         "Statut",
    "col_detail":         "Détail",
    "col_remediation":    "Remédiation",
    "status_ok":          "[green]✔[/green]",
    "status_ko":          "[red]✘[/red]",
    "status_present":     "[green]installé[/green]",
    "status_absent":      "[dim]absent[/dim]",
    "status_choose":      "[yellow]à choisir[/yellow]",
    "status_unknown":     "[yellow]?[/yellow]",
    "doctor_fix_hint":    "ℹ Utilisez [bold]dsoxlab doctor --fix[/bold] pour tenter la remédiation automatique.",
    "doctor_manual_hint":
        "ℹ [bold]--fix[/bold] ne sait pas corriger ce qui manque : appliquez "
        "la remédiation indiquée à la main.",

    # ── console — résultat check ──────────────────────────────────────────────
    "check_result_title":       "Résultat : {lab_id}",
    "check_result_tests_passes": "{passed}/{total} tests",
    "check_result_hint_used":   "1 indice utilisé, [yellow]-{cost} pts[/yellow]",
    "check_result_hints_used":  "{count} indices utilisés, [yellow]-{cost} pts[/yellow]",

    # ── console — indice ──────────────────────────────────────────────────────
    "hint_panel_title": "[bold]Indice[/bold]",
    "hint_label":       "💡 Indice {index}/{total}",
    "hint_costs":       "[dim]Coût : [red]-{cost} pts[/red]   Pénalité totale hints : [red]-{total} pts[/red][/dim]",

    # ── console — scores ──────────────────────────────────────────────────────
    "no_scores":          "Aucun résultat enregistré.",
    "scores_table_title": "Scores enregistrés",
    "col_lab":            "Lab",
    # "col_score" est déjà défini dans la section « colonnes » ci-dessus —
    # le redéfinir ici écrasait silencieusement la première valeur (F601).
    "col_tests":          "Tests",
    "col_hints":          "Hints",
    "col_validated_at":   "Validé le",

    # ── infra — libvirt ───────────────────────────────────────────────────────
    "libvirt_domain_not_found":
        "Aucun domaine libvirt ne correspond à l'hôte « {host} ». "
        "Noms essayés : {tried}. Domaines existants : {domains}.",
    "libvirt_no_domain":  "aucun",

    # ── Erreurs levées hors de cli.py ─────────────────────────────────────────
    # La CLI les rend par `error(str(exc))` : le texte d'une exception EST de
    # l'interface, au même titre qu'un `help=`. Il vivait en dur, en français,
    # dans infra/, runtimes/, services/ et templates/, et sortait tel quel sous
    # DSOXLAB_LANG=en. C'est exactement le chemin que suit un apprenant quand
    # quelque chose casse.
    "err_terraform_missing":
        "terraform est absent du PATH : il provisionne les machines des labs vm.\n"
        "Installe-le : https://developer.hashicorp.com/terraform/install",
    "err_terraform_host_unsupported":
        "--host non implémenté pour le provider « {provider} ».",
    "err_ansible_runner_missing":
        "ansible-runner n'est pas installé. Lance : "
        "uv tool install --force --with ansible-runner dsoxlab "
        "ou : pipx inject dsoxlab ansible-runner",
    "err_ansible_playbook_missing":
        "ansible-playbook est introuvable, ni dans le PATH ni à côté de "
        "dsoxlab : un lab ne peut pas jouer son setup.yaml sans lui. ansible-runner pilote ansible-core mais "
        "ne l'installe pas. Lance : uv tool install ansible-core",
    "err_ansible_playbook_file_missing": "Playbook absent : {path}",
    "err_credentials_loader_unsupported":
        "Loader credentials non implémenté pour le provider « {provider} ». "
        "Voir src/dsoxlab/infra/credentials.py.",
    "err_credentials_outscale_file":
        "Fichier {path} absent. Configure tes credentials Outscale via "
        "« oapi-cli configure » (ou crée le JSON manuellement).",
    "err_credentials_outscale_json": "{path} : JSON invalide ({error}).",
    "err_credentials_profile_unknown":
        "Profil « {profile} » introuvable dans {path}. Profils disponibles : "
        "{profiles}. Précise-le via meta.yml: {option}, ou {env}=<name>.",
    "err_credentials_profile_unknown_plain":
        "Profil « {profile} » introuvable dans {path}. Profils : {profiles}.",
    "err_credentials_fields_required":
        "Profil « {profile} » dans {path} : {fields} requis.",
    "err_credentials_aws_file":
        "Fichier {path} absent. Configure-le via « aws configure ».",
    "err_credentials_gcp_file":
        "Fichier {path} absent. Configure-le via "
        "« gcloud auth application-default login ».",
    "err_credentials_azure_file":
        "Fichier {path} absent. Configure-le via « az login ».",
    "err_credentials_proxmox_file":
        "Fichier {path} absent. Crée-le manuellement avec un token API "
        "Proxmox (api_url, token_id, token_secret).",
    "err_inventory_not_provisioned":
        "Aucun hôte n'a d'adresse : l'infrastructure du lab n'est pas "
        "provisionnée.",
    "err_inventory_target_unknown":
        "target_fqdn « {fqdn} » n'est pas dans la liste des hôtes connus : {known}",
    "err_inventory_role_unknown":
        "role « {role} » → « {fqdn} » n'est pas dans la liste des hôtes "
        "connus : {known} (host non déclaré dans meta.yml, ou non provisionné).",
    "cloud_init_degrade":
        "{host} : cloud-init a terminé en erreur (code {code}). Les paquets "
        "qu'il installe au premier démarrage manquent peut-être, et les labs "
        "qui en dépendent échoueront. Détail :\n{detail}",
    "cloud_init_sans_detail": "cloud-init n'a rien dit de plus.",
    "err_host_ready_timeout":
        "{fqdn} injoignable en SSH après {timeout}s "
        "(cloud-init trop long, ou VM en échec de démarrage).",
    "err_snapshot_provider_unsupported":
        "Snapshots non encore implémentés pour le provider « {provider} ». "
        "Voir src/dsoxlab/infra/snapshot/__init__.py pour ajouter un backend.",
    "err_snapshot_no_disk":
        "Le snapshot « {snapshot} » du domaine {domain} n'a figé aucun disque : "
        "il n'y a rien où revenir. Le reprendre avec dsoxlab run.",
    "err_snapshot_no_base":
        "Snapshot « {snapshot} » du domaine {domain} : impossible de savoir "
        "quel disque « {disk} » recouvre. Un retour arrière jetterait le "
        "mauvais fichier.",
    "err_snapshot_no_capacity":
        "libvirt n'indique pas la taille de {path} : un fichier de "
        "recouvrement ne peut pas être recréé sans elle.",
    "err_snapshot_not_top_layer":
        "Le snapshot « {snapshot} » n'est plus la couche du dessus du disque "
        "« {disk} » de {domain} : le domaine écrit dans {found}, le snapshot a "
        "créé {expected}. Revenir en arrière ici jetterait des écritures que "
        "le snapshot n'a jamais couvertes.",
    "err_vm_snapshot_required":
        "Le lab {lab_id} déclare snapshot_required: true et le point de "
        "reprise n'a pas pu être pris sur {host} : {error}\n"
        "Le lab n'est PAS démarré, car il tournerait sans le filet qu'il "
        "réclame. Réparer l'hyperviseur, ou déclarer snapshot_required: false "
        "dans son lab.yaml.",
    "err_runtime_unavailable":
        "Le runtime « {runtime} » n'est pas disponible sur cette machine. "
        "Installe les dépendances (`dsoxlab instructor bootstrap`), ou "
        "utilise un lab compatible avec un autre runtime.",
    "err_runtime_type_unknown": "RuntimeType inconnu : {rt_type}",
    "err_service_network_failed":
        "Impossible de créer le réseau « {name} » :\n{detail}",
    "err_service_port_closed":
        "Le service « {name} » n'a pas ouvert le port {port} en {timeout}s.",
    "err_service_probe_failed":
        "Le service « {name} » n'a jamais répondu à « {probe} » en {timeout}s.",
    "err_service_start_failed":
        "Le démarrage du service « {name} » a échoué :\n{detail}",
    "err_service_post_start_failed":
        "L'initialisation du service « {name} » a échoué sur « {command} » :\n{detail}\n"
        "Conteneur {container} : docker logs {container}",
    "err_service_container_stopped":
        "Le service « {name} » ne tourne plus, son initialisation ne peut pas "
        "être jouée.\nConteneur {container}, sorti avec le code {code}.\n"
        "Dernières lignes :\n{logs}",
    "err_vm_setup_missing":
        "Le lab {lab_id} doit fournir setup.yaml à la racine (contrat dsoxlab "
        "pour runtime: vm). Fichier attendu : {path}",
    "err_vm_reset_hote_muet":
        "{host} ne répond pas en SSH après le retour au point de reprise de {lab_id} : {error}\n"
        "La machine a redémarré, mais setup.yaml n'a pas été rejoué. "
        "Vérifiez-la avec dsoxlab infra status, puis relancez dsoxlab reset {lab_id}.",
    "err_vm_setup_failed":
        "setup.yaml a échoué pour {lab_id} sur la target « {target} » (rc={rc}, status={status}).{detail}",
    "cmd_logs_help": "Consulte les diagnostics Ansible locaux.",
    "cmd_logs_list": "Liste les traces Ansible conservées.",
    "cmd_logs_show": "Lit une trace Ansible locale.",
    "logs_unavailable": "Trace indisponible ou identifiant invalide.",
    "logs_sensitive": "La sortie locale peut contenir des données sensibles. Vérifiez-la avant tout partage.",
    "cmd_config_help": "Gère les préférences locales de l’utilisateur.",
    "cmd_config_get": "Lit une préférence effective.",
    "cmd_config_reset": "Retire une préférence enregistrée.",
    "cmd_config_set": "Modifie une préférence utilisateur prise en charge.",
    "cmd_config_show": "Affiche les préférences effectives et leur provenance.",
    "prefs_unknown": "Préférence inconnue : {setting}",
    "prefs_invalid": "Préférence invalide : {setting}",
    "prefs_schema": "Schéma de configuration absent ou non pris en charge.",
    "prefs_saved": "Préférence enregistrée. Les surcharges d’environnement restent actives.",
    "ansible_censored": "Sortie masquée par Ansible no_log.",
    "ansible_interrupted_trace": "Playbook interrompu.",
    "ansible_no_diagnostic": "Aucun détail disponible ; vérifiez les prérequis du poste et le journal.",
    "ansible_sans_message": "(aucun message)",
    "ansible_tache_en_echec": "{tache} ({hote}, {cause}) : {message}",
    "ansible_cause_injoignable": "injoignable",
    "ansible_cause_echec": "échec",
    "ansible_autres_echecs":
        "  … et {count} autre(s) tâche(s) en échec, voir la trace",
    "ansible_trace_conservee":
        "  Sortie complète d'ansible : {path}",
    "err_vm_cleanup_missing":
        "Le lab {lab_id} doit fournir cleanup.yaml à la racine (contrat "
        "dsoxlab pour runtime: vm). Fichier attendu : {path}",
    "shell_playbook_task": "tâche en échec",
    "err_shell_playbook_failed":
        "{playbook} a échoué pour {lab_id} sur localhost (rc={rc}, status={status}). "
        "Le lab n'est pas prêt : corrigez le playbook, puis relancez la commande.",
    "err_vm_cleanup_failed":
        "cleanup.yaml a échoué pour {lab_id} sur la target « {target} » "
        "(rc={rc}, status={status}).{detail}",
    "err_vm_no_target":
        "Le lab {lab_id} (runtime: vm) doit déclarer au moins une target "
        "dans runtime.targets[] de lab.yaml.",
    "err_vm_target_unknown":
        "Target « {name} » inconnue pour le lab {lab_id}. "
        "Targets disponibles : {available}",
    "err_vm_no_meta":
        "Pas de meta.yml trouvé en remontant depuis {path}. "
        "dsoxlab ne peut pas dériver l'inventory.",
    "err_vm_meta_invalid": "meta.yml invalide : {path}",
    "err_lab_not_found": "Lab introuvable : {lab_id}",
    "err_template_terraform_missing":
        "Template Terraform absent pour le provider « {provider} ». "
        "Providers packagés dans dsoxlab : {available}",
    "err_template_cloud_init_missing":
        "Template cloud-init absent pour la distribution « {distro} ». "
        "Distros packagées : {available}",

    # ── verrou d'écriture par dépôt (issue #81) ─────────────────────────────
    "lock_busy":
        "Une autre commande dsoxlab travaille déjà sur ce dépôt : "
        "« {command} » (PID {pid}, depuis {age}). Rien n'a été modifié.",
    "lock_busy_anonymous":
        "Une autre commande dsoxlab travaille déjà sur ce dépôt "
        "(verrou : {path}). Rien n'a été modifié.",
    "lock_busy_hint":
        "Attends qu'elle se termine, ou arrête-la. Un verrou laissé par un "
        "processus mort se relâche tout seul : il n'y a aucun fichier à "
        "supprimer à la main.",

    # ── interruption d'une opération longue (issue #82) ─────────────────────
    "interrupt_notice_first":
        "Interruption demandée. On laisse l'étape en cours se terminer pour "
        "ne rien laisser à moitié écrit. Un second Ctrl-C arrête tout de suite.",
    "interrupt_notice_second":
        "Seconde interruption : arrêt immédiat.",
    "interrupt_resume":
        "Rejoue pour reprendre là où ça s'est arrêté : {cmd}",
    "interrupted_hard":
        "Tu as interrompu deux fois : l'opération a été tuée au lieu d'être "
        "close, ce qu'elle laisse derrière elle peut être incomplet.",
    "interrupted_terraform_init":
        "Interrompu pendant le téléchargement du provider Terraform. "
        "Aucune ressource n'a été créée.",
    "interrupted_terraform_apply":
        "Interrompu : Terraform s'est arrêté et a enregistré son état. Ce "
        "qu'il avait déjà créé reste en place, et le state le connaît.",
    "interrupted_terraform_destroy":
        "Interrompu : Terraform s'est arrêté et a enregistré son état. Une "
        "partie de l'infrastructure est encore debout.",
    "interrupted_ansible":
        "Interrompu : le playbook s'est arrêté en cours de route. La machine "
        "peut être partiellement configurée ; les playbooks des labs sont "
        "idempotents.",
    "interrupted_services":
        "Interrompu pendant le démarrage des services du lab. Un conteneur "
        "peut être debout sans avoir été initialisé.",
    "interrupted_hosts_wait":
        "Interrompu pendant l'attente des machines en SSH. L'infrastructure, "
        "elle, est en place.",
    "interrupted_bootstrap":
        "Interrompu pendant la pose du socle du catalogue. Les machines sont "
        "debout, et le socle n'est pas enregistré : dsoxlab provision reprend "
        "ici.",
    "interrupted_tests":
        "Interrompu : les tests ont été arrêtés. Rien n'a été enregistré, "
        "cette tentative ne te coûte aucun point.",
    "interrupted_session":
        "Interrompu : la session du lab s'est refermée. Ton travail est intact.",
    "interrupted_unknown":
        "Interrompu par Ctrl-C.",
    # ── exam_passing_score — le verdict d'un examen blanc ─────────────────────
    "field_exam_score": "[bold]Seuil de réussite :[/bold]",
    "col_verdict":   "Verdict",
    "verdict_pass":  "reçu",
    "verdict_fail":  "recalé",
    "exam_passed":
        "Examen réussi : {pct} % du barème, pour un seuil de {threshold} %.",
    "exam_failed_blocking": (
        "Épreuve refusée : vous obtenez {pct} % du barème, ce qui franchit le "
        "seuil de {threshold} %, et l'épreuve est pourtant refusée. Un "
        "contrôle bloquant a échoué, et aucune note ne le compense :\n"
        "{checks}"
    ),
    # Le même refus, quand le total ne franchit PAS le seuil : deux choses
    # manquent, et le dire évite de chercher la seule qu'on nomme.
    "exam_failed_blocking_et_score": (
        "Épreuve refusée pour deux raisons. Un contrôle bloquant a échoué, et "
        "aucune note ne le compense :\n"
        "{checks}\n"
        "Et votre total, {pct} % du barème, reste sous le seuil de "
        "{threshold} %."
    ),

    "exam_failed":
        "Examen échoué : {pct} % du barème, sous le seuil de {threshold} %. "
        "Rejoue le lab : dsoxlab reset, puis dsoxlab run.",

    # ── clés inconnues dans un fichier du contrat ─────────────────────────────
    "stale_doc_header":
        "\n[bold red]Doc du moteur recopiée ici, et devenue fausse :[/bold red]",
    "doc_perimee_list_labs_avant":
        "{file} : \u00ab {excerpt} \u00bb est faux depuis dsoxlab {since} : "
        "validate-structure signale seul les labs qu'il ne peut pas charger et "
        "ceux déclarés mais absents. Renvoyez plutôt au moteur "
        "(docs/{page} de dsoxlab).",
    "doc_perimee_status_joignabilite":
        "{file} : \u00ab {excerpt} \u00bb est faux depuis dsoxlab {since} : "
        "`dsoxlab status` donne l'état d'un lab ; la joignabilité des hôtes, "
        "c'est `dsoxlab infra status` (docs/{page} de dsoxlab).",
    "doc_perimee_runtime_host":
        "{file} : \u00ab {excerpt} \u00bb : `runtime.host` n'a jamais été lu ; "
        "l'hôte se déclare dans `runtime.targets[].host` (docs/{page} de dsoxlab).",
    "doc_perimee_fixtures_a_plat":
        "{file} : \u00ab {excerpt} \u00bb est faux depuis dsoxlab {since} : une "
        "fixture garde son chemin déclaré sous le workdir (docs/{page} de dsoxlab).",
    "unknown_keys_header": "\n[bold red]Clés que personne ne lit :[/bold red]",
    "catalog_issues_header":
        "\n[bold red]Labs que le moteur ne voit pas :[/bold red]",
    "lab_yaml_illisible":
        "ce lab.yaml existe mais le moteur ne sait pas le charger ({raison}), "
        "il est donc absent de tous les autres contrôles, et de « list-labs »",
    "lab_yaml_illisible_position":
        "ce lab.yaml existe mais le moteur ne sait pas le charger, il est donc "
        "absent de tous les autres contrôles, et de « list-labs ». {raison} "
        "(ligne {ligne}, colonne {colonne})",
    "lab_declare_absent":
        "la section « {section} » déclare « {chemin} », or il n'y a aucun "
        "lab.yaml à cet emplacement : rien ne le chargera jamais",
    "unknown_key":
        "« {field} » ne fait pas partie du contrat. dsoxlab l'ignore, donc ce que "
        "tu voulais déclarer ne se produit jamais. Retire-la, ou consulte "
        "docs/contract-v1.fr.md.",
    "unknown_key_suggest":
        "« {field} » ne fait pas partie du contrat, et dsoxlab l'ignore. "
        "La clé la plus proche qu'il lit vraiment, à ce niveau, est "
        "« {suggestion} ».",

    # ── #138 : un exécutable absent se nomme, il ne se plante pas ──
    "err_executable_introuvable":
        "« {nom} » n'est pas installé, ou n'est pas dans ton PATH. dsoxlab en a besoin pour cette commande : installe-le, puis relance.",
    "err_fichier_introuvable":
        'Fichier introuvable : « {nom} ».',
    # ── #542 : le shell est resté dans un dossier supprimé (par un reset, par exemple) ──
    "err_dossier_courant_disparu":
        "Le dossier où tu es n'existe plus : il a été supprimé, puis "
        "peut-être recréé (un reset le fait). Reviens-y avec "
        "« cd {dossier} », puis relance la commande.",

    # ── #132 : un « 0 lab » muet oblige à chercher ailleurs ──
    "detail_labs_ecart":
        "{ecart} des {presents} fichiers lab.yaml présents sur le disque n'ont pas pu être chargés. « dsoxlab list-labs » les nomme et dit pourquoi.",

    # ── #90 / #134 : la complétion sous un nom qui la nomme ──
    "cmd_completion_help":
        "Installe ou imprime le script d'auto-complétion du shell.",

    # ── #90 / #134 : la complétion sous un nom qui la nomme ──
    "cmd_completion_install_help":
        "Installe l'auto-complétion pour le shell courant (zsh, bash).",

    # ── #90 / #134 : la complétion sous un nom qui la nomme ──
    "cmd_completion_show_help":
        "Imprime le script de complétion sur la sortie standard, sans rien écrire.",

    # ── #90 / #134 : la complétion sous un nom qui la nomme ──
    "opt_completion_shell":
        "Shell visé (zsh, bash, fish). Par défaut, le shell courant.",

    # ── #90 / #134 : la complétion sous un nom qui la nomme ──
    "install_deprecie":
        "« dsoxlab install » est déprécié depuis 0.1.62 et sera retiré en 0.3.0. "
        "Utilise « dsoxlab completion install », qui fait la même chose sous "
        "un nom qui le dit. Le wrapper de ~/.local/bin n'est plus écrit : "
        "uv tool install et pipx y posent déjà le leur.",

    # ── fixtures refusées à l'exécution (runtimes/shell.py) ─────────────────
    "fixture_lab_injouable":
        "Le lab « {lab} » ne peut pas démarrer : {count} fixture(s) déclarée(s) "
        "ne peuvent pas être copiées. Sans elles, le répertoire de travail "
        "serait vide et il n'y aurait rien à faire.",
    "fixture_introuvable":
        "« {fixture} » est déclarée dans runtime.fixtures mais absente de "
        "fixtures/",
    "fixture_hors_workdir":
        "« {fixture} » sort du workdir : un chemin de fixture est relatif à "
        "fixtures/, sans « .. » ni chemin absolu",
    # ── Compte et envoi des preuves ───────────────────────────────────────────
    'cmd_login_help':
        'Se connecter au portail que ce catalogue déclare, pour pouvoir y envoyer ses preuves',
    'cmd_logout_help':
        'Oublier la session locale de ce portail',
    'cmd_push_help':
        "Envoyer ses tentatives enregistrées vers son compte, fusionnées avec ce qu'il porte déjà",
    'opt_login_no_browser':
        "Pas de navigateur ici : afficher l'URL à ouvrir ailleurs, puis recopier l'URL d'arrivée",
    'opt_push_history':
        "Montrer les derniers envois vers le portail, gardés sur cette machine, et s'arrêter là",
    'push_historique_vide':
        'Aucun envoi enregistré sur cette machine.',
    'push_historique_ligne':
        '{at}  {outcome}  +{added} / {duplicates} déjà là / {excluded} écartée(s) · total {total}, révision {revision} · {portal} · erreur : {error}',
    'push_historique_written':
        'écrit   ',
    'push_historique_current':
        'à jour  ',
    'push_historique_failed':
        'refusé  ',
    'workspace_last_sync_written':
        'envoyé',
    'workspace_last_sync_current':
        'déjà à jour',
    'workspace_last_sync_failed':
        'refusé',
    'workspace_last_sync':
        'Dernier envoi',
    'opt_push_dry_run':
        "Dire ce qui partirait et s'arrêter là : rien ne quitte cette machine, et aucune session n'est demandée",
    'login_ouvrir_cette_url':
        "Ouvrez cette URL sur une machine qui a un navigateur. La page "
        "d'arrivée restera blanche, ou dira qu'elle ne peut pas se connecter, "
        "et c'est normal : dans ce mode, rien n'écoute à l'adresse de retour. "
        "Seule compte l'adresse où vous arrivez.",
    'login_entree_colle':
        '[Entrée seule : coller le presse-papiers]',
    'login_presse_papiers_lu':
        'Presse-papiers lu : {taille} caractères.',
    'login_presse_papiers_vide':
        "Le presse-papiers est vide : copiez le code affiché par la page, puis appuyez sur Entrée.",
    'login_saisie_vide':
        "Rien n'a été saisi : collez le code affiché par la page, ou tapez-le.",
    'login_coller_le_retour':
        "Collez l'adresse où le navigateur est arrivé, lue dans sa barre "
        "d'adresse (ou le code seul)",
    'login_echoue':
        'La connexion a échoué : {code}.',
    'login_ouvrir_puis_recopier':
        "Ouvrez cette URL dans un navigateur et connectez-vous. La page "
        "d'arrivée affiche votre code : recopiez-le ci-dessous.",
    'sync_session_autre_portail':
        "La session enregistrée pour cet émetteur a été obtenue pour un autre "
        "portail : ce catalogue déclare une autre API, un autre domaine OAuth "
        "ou un autre client. Rien n'a été envoyé. Reconnectez-vous si vous "
        "faites confiance à ce catalogue.",
    'sync_retour_ambigu':
        "Ce catalogue déclare à la fois learning.sync.callback_url et "
        "learning.sync.callback_port. Une seule des deux peut être l'adresse "
        "de retour enregistrée : gardez celle que déclare le client OAuth.",
    'sync_retour_absent':
        "Ce catalogue ne déclare aucune adresse de retour : renseignez "
        "learning.sync.callback_url pour une page qui affiche le code, ou "
        "learning.sync.callback_port pour une boucle locale.",
    'login_echoue_suite':
        "La cause habituelle est une URL de retour tronquée ou réécrite en "
        "chemin : recopiez-la entière depuis la barre d'adresse, et relancez "
        "dsoxlab login.",
    'login_port_occupe':
        "Le port {port} est déjà pris, et c'est le seul que le portail accepte comme adresse de retour. Libérez-le, ou connectez-vous avec --no-browser.",
    'login_reussi':
        'Connecté à {portail}.',
    'login_ou_vit_le_jeton':
        "La session est gardée sous XDG_STATE_HOME, lisible par vous seul, et jamais dans le catalogue. dsoxlab logout l'oublie.",
    'logout_fait':
        'Session locale de {portail} oubliée.',
    'logout_rien_a_faire':
        'Aucune session locale pour ce portail : rien à faire.',
    'logout_revocation':
        "Ceci n'efface que le fichier local. Pour révoquer le jeton lui-même, déconnectez-vous du portail dans votre navigateur.",
    'push_essai':
        "{preuves} tentative(s) partiraient. Rien n'a quitté cette machine.",
    'push_connectez_vous':
        "Jouez d'abord dsoxlab login.",
    'push_charge_refusee_suite':
        'Le portail garde un historique borné. Remettez la preuve en fichier plutôt : dsoxlab export --out preuve.json.',
    'push_refuse':
        "Le portail a refusé l'écriture : {statut} {code}.",
    'push_refuse_suite':
        "Rien n'a été écrit. Vos résultats locaux sont intacts.",
    'push_rejoue':
        'Le portail avait déjà enregistré cette écriture exacte : rejouée, sans second effet.',
    'push_rien_a_ajouter':
        "Le compte portait déjà exactement ces {total} tentative(s) : rien d'écrit, révision {revision} inchangée.",
    'push_reussi':
        '{ajoutees} tentative(s) ajoutée(s). Le compte en porte désormais {total}, en révision {revision}.',
    'push_doublons':
        '{doublons} tentative(s) étaient déjà sur le compte, et y ont été laissées telles quelles.',
    'push_allege':
        "{degradees} tentative(s) ancienne(s) sont parties sans leur détail par critère, pour que vos preuves tiennent dans la limite du compte. Le détail reste dans votre historique local.",
    'push_injoignable':
        "Le portail n'a pas répondu. Rien n'a été écrit, donc rejouer dsoxlab push est sans risque.",
    'push_conflit_persistant':
        "Quelqu'un a écrit sur ce compte pendant notre fusion, trois fois de suite. Rien n'est perdu ; rejouez dsoxlab push.",
    'push_operation_reutilisee':
        "Le portail a vu cet identifiant d'écriture servir pour un autre contenu. C'est un défaut de dsoxlab, pas quelque chose à réessayer : merci de le signaler.",
    'push_compte_supprime':
        'Ce compte a été supprimé sur le portail. Jouez dsoxlab logout pour retirer la session locale.',
    'push_ecart_lab_absent_du_catalogue':
        "{count} tentative(s) n'ont pas été envoyées : leur lab n'est plus dans ce catalogue, renommé, déplacé ou supprimé. Le portail ne sait pas les ranger, et les envoyer masquerait toutes les autres. Rien à corriger de votre côté.",
    'push_ecart_type_validation':
        "{count} tentative(s) n'ont pas été envoyées : un lab de validation défend un guide et ne note personne.",
    'push_ecart_type_inconnu':
        "{count} tentative(s) n'ont pas été envoyées : le portail ne connaît pas leur type de lab.",
    'push_ecart_champ_hors_contrat':
        "{count} tentative(s) n'ont pas été envoyées : un champ sort de ce que le portail accepte.",
    'push_ecart_catalogue_reserve':
        "{count} tentative(s) n'ont pas été envoyées : l'identifiant de ce catalogue tombe dans un espace que le portail se réserve.",
    'push_ecart_compte_incoherent':
        "{count} tentative(s) n'ont pas été envoyées : plus de tests réussis que joués, ou une note au-dessus de son propre barème.",
    'push_ecart_verdict_contradictoire':
        "{count} tentative(s) n'ont pas été envoyées : validées avec un test raté, ce que le portail refuse pour le document entier.",
    'push_ecart_ligne_illisible':
        "{count} ligne(s) de l'historique local n'ont pas pu être lues.",
    'push_ecart_document_illisible':
        "L'historique local n'a pas pu être lu du tout : rien n'a été envoyé.",
    'sync_non_declare':
        "Ce catalogue ne déclare aucune synchronisation : il n'y a rien où se connecter, et rien à envoyer. dsoxlab export écrit la même preuve dans un fichier, sans aucun compte.",
    'sync_protocole_inconnu':
        "Ce catalogue déclare le protocole {declare}, que cette version ne parle pas. Attendu : {attendu}. Rien n'a été envoyé : une charge émise au hasard serait acceptée puis illisible.",
    'sync_declaration_incomplete':
        "Le bloc learning.sync de ce catalogue est incomplet : {champs} manquant(s). C'est à l'auteur du catalogue de le corriger.",
    'sync_url_refusee':
        "learning.sync.{champ} ne peut pas être utilisé : {raison}",
    'sync_sans_session':
        'Aucune session pour ce portail : dsoxlab login en ouvre une.',
    'sync_session_expiree':
        "La session de ce portail a expiré et n'a pas pu être renouvelée. Rejouez dsoxlab login.",
    'sync_trop_de_lignes':
        'Le compte porterait {lignes} tentatives, au-delà des {max} que le portail garde. Il refuse en bloc plutôt que de tronquer.',
    'sync_charge_trop_grosse':
        'La charge pèse {taille} octets, au-delà des {max} que le portail accepte.',
    'sync_charge_compressee_trop_grosse':
        'Compressée, la charge pèse {taille} octets, au-delà des {max} que le portail stocke.',
    'sync_corps_trop_gros':
        'Le corps de la requête pèse {taille} octets, au-delà des {max} permis.',

    # ── vm : une VM en une commande (#401) ─────────────────────────────────
    'cmd_vm_help':
        'Des VM en une commande, sans meta.yml : create, ssh, list, destroy.',
    'cmd_vm_create_help':
        'Crée une VM et rend la main quand elle répond en SSH. Aucun fichier à écrire.',
    'cmd_vm_ssh_help':
        'Ouvre une session SSH sur une VM.',
    'cmd_vm_list_help':
        'Les VM créées par vm create, avec leur taille et leur adresse.',
    'cmd_vm_destroy_help':
        'Détruit une VM et tout ce qui a été créé pour elle.',
    'arg_vm_nom':
        'Nom de la VM : minuscules, chiffres et tirets. Il devient <nom>.lab.',
    'opt_vm_distro':
        'Distribution.',
    'opt_vm_ram':
        'Mémoire, en Mo.',
    'opt_vm_cpu':
        'Nombre de vCPU.',
    'opt_vm_disk':
        'Taille du disque système, en Go.',
    'opt_vm_extra_disk':
        "Taille d'un second disque vide (/dev/vdb), en Go. 0 : aucun.",
    'opt_vm_provider':
        "kvm ou incus. Par défaut : kvm s'il est là, sinon incus.",
    'vm_nom_refuse':
        '« {nom} » ne peut pas être un nom de VM : minuscules, chiffres et tirets seulement, en commençant par une lettre, 32 caractères au plus.',
    'vm_inconnue':
        "Aucune VM ne s'appelle « {nom} ».",
    'vm_connues':
        'VM connues : {noms}',
    'vm_distro_inconnue':
        'Distribution « {distro} » inconnue. Disponibles : {distros}.',
    'vm_aucun_hyperviseur':
        'Aucun hyperviseur sur ce poste : ni KVM (virsh et /dev/kvm), ni Incus.',
    'vm_aucun_hyperviseur_suite':
        'dsoxlab doctor --fix installe KVM et libvirt.',
    'vm_provider_inconnu':
        'Le provider « {provider} » ne crée pas de VM ici. Disponibles : {providers}.',
    'vm_existe_deja':
        'Une VM « {nom} » existe déjà ({dossier}).',
    'vm_existe_deja_suite':
        "Pour s'y connecter : dsoxlab vm ssh {nom}. Pour repartir de zéro : dsoxlab vm destroy {nom}.",
    'vm_machine_deja_la':
        'Une machine « {machine} » existe déjà dans {provider}, créée par autre chose (un catalogue ?). Choisissez un autre nom.',
    'vm_aucun_sous_reseau':
        'Plus aucun sous-réseau libre entre 10.10.100.0/24 et 10.10.199.0/24.',
    'vm_cle_echouee':
        "La clé SSH de la VM n'a pas pu être créée : {sortie}",
    'vm_creation':
        'VM {nom} : {distro}, {ram} Mo, {cpu} vCPU, {disk} Go, sur {provider}, réseau {cidr}.',
    'vm_echec_suite':
        'Des ressources existent peut-être déjà. Pour les retirer : dsoxlab vm destroy {nom}',
    'vm_prete':
        'La VM {nom} est prête ({ip}).',
    'vm_prete_suite':
        "Pour s'y connecter : dsoxlab vm ssh {nom}, ou ssh {fqdn}.",
    'vm_aucune':
        'Aucune VM créée par dsoxlab vm create.',
    'vm_titre_liste':
        'VM',
    'vm_col_nom':
        'Nom',
    'vm_col_provider':
        'Provider',
    'vm_col_distro':
        'Distribution',
    'vm_col_taille':
        'Taille',
    'vm_col_adresse':
        'Adresse',
    'vm_taille':
        '{ram} Mo · {cpu} vCPU · {disk} Go',
    'vm_detruite':
        'VM {nom} détruite, et ses fichiers retirés.',
}
