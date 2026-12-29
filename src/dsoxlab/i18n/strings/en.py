"""English translations (default)."""

STRINGS: dict[str, str] = {
    # ── App ───────────────────────────────────────────────────────────────────
    "app_help": "dsoxlab: DevSecOps XL Labs. Control your labs from the terminal.",
    "accueil_baseline": "Verifiable labs, driven from the terminal.",
    "accueil_etat_aucun": "No catalog installed yet.",
    "accueil_etat_actif": "Active catalog:",
    "accueil_etat_sans_actif": "Catalogs installed, but none active.",
    "accueil_titre_suite": "What to do next",
    "accueil_geste_add": "install a catalog of labs",
    "accueil_geste_demo": "one lab, with nothing to clone",
    "accueil_geste_use": "choose the active catalog",
    "accueil_geste_liste": "list the labs available",
    "accueil_geste_start": "play one, from end to end",
    "accueil_geste_doctor": "what this machine can do, and what is missing",
    "accueil_catalogues_detail":
        "dsoxlab catalog list describes each one",
    "accueil_titre_catalogues": "Catalogs you can add",
    "accueil_pied": "dsoxlab --help · dsoxlab fullhelp for the full guide",
    "accueil_titre_parcours": "The whole path, if you would rather drive it yourself",
    "accueil_parcours_start": "plays every step below on its own",
    "accueil_parcours_1": "install a catalog",
    "accueil_parcours_2": "make it the active one",
    "accueil_parcours_3": "the SSH key the lab machines use",
    "accueil_parcours_4": "the hypervisor, when the repository declares several",
    "accueil_parcours_5": "bring the machines up",
    "accueil_parcours_6": "prepare and open the lab",
    "accueil_parcours_7": "have your work graded",

    # ── Global options ────────────────────────────────────────────────────────
    "opt_help":     "Show this message and exit.",
    "opt_lab_home": "Root of the lab catalog (default: auto-detected).",
    "opt_json":           "JSON output, meant for programs (editor extension, dashboard). Nothing else is printed.",
    "opt_level":    "Filter by level: the `level` field of each lab.yaml",
    "opt_section":
        "Filter by section: the `section` field of each lab.yaml, or "
        "`repo.category` from meta.yml when the lab declares none",
    "opt_list_labs_all": "Ignore the active context (dsoxlab use) for this listing",
    "opt_list_labs_drafts": "Also list the labs declared status: draft, marked as such",
    "opt_scores_ui": "Print the filtered results view for one lab (JSON), the only form an interface may read",
    "scores_ui_exige_lab": "--ui needs --lab ID",
    "opt_course_json": "Print the course as a JSON document (Markdown source, sections, position), for a viewer that renders it itself",
    "opt_challenge_json": "Print the challenge brief as a JSON document (Markdown source), for a viewer that renders it itself",
    "opt_course_drafts": "Show the course of a lab declared status: draft",
    "opt_catalog_list_drafts": "Also list the catalogues the manifest marks draft",
    "lab_brouillon_info":
        "{lab_id} is a draft (status: draft): it is hidden from list-labs, next "
        "and progress, and its attempts are neither exported nor pushed.",
    "lab_brouillon_marque": "draft",
    "catalog_marque_brouillon": "(draft)",
    "course_brouillon":
        "{lab_id} is a draft (status: draft): its course is not published yet. "
        "Its author reads it with dsoxlab course {lab_id} --drafts",
    "list_labs_vide_par_contexte":
        "No lab matches both the active context ({label}) and your filters, "
        "while {count} lab(s) match without the context.\n"
        "  dsoxlab list-labs --all ...   ignores the context for this listing\n"
        "  dsoxlab use --reset           clears it",
    "opt_type":     "Filter by type: lab, challenge or capstone",
    "opt_bloc":     "Filter by bloc number (the position of the section in meta.yml)",
    "opt_top":      "Number of displayed results",
    "opt_doctor_strict":
        "exit 9 if a required check fails, 10 if it could not be measured (for a script, not a human)",
    "opt_fix":      "Attempt automatic remediation of missing components.",
    "opt_no_pager": "Print everything at once instead of paging output longer than the screen.",
    "opt_use_provider":
        "Infra provider to activate (e.g. kvm, outscale, incus). "
        "Overridden by DSOXLAB_PROVIDER. Persisted across commands.",
    "opt_provision_prune":
        "Destroy the machines the Terraform state holds but this meta.yml does "
        "not declare (left by another checkout of the same repository)",
    "hotes_hors_contrat":
        "The Terraform state of '{repo}' holds machines that this meta.yml does "
        "not declare: {hosts}. Another checkout of the same repository (a clone "
        "or a git worktree) most likely created them, since both share one state. "
        "Applying would destroy them, so nothing was changed.",
    "hotes_hors_contrat_geste":
        "Run `dsoxlab {geste}` from the checkout that declares them, or bring "
        "this one up to date (git pull).\nTo really destroy them: "
        "dsoxlab provision --prune",
    "provision_prune_hotes":
        "--prune: these machines are not declared in meta.yml and will be "
        "destroyed: {hosts}",
    "destroy_hotes_hors_contrat":
        "This destroy also removes machines that this meta.yml does not declare: "
        "{hosts}. Another checkout of the same repository may still be using them.",
    "opt_provision_bootstrap":
        "Replay the catalog's foundation (infra.bootstrap) even if it is already "
        "in place",
    "bootstrap_starting":
        "Setting up the catalog's foundation ({playbook}) on {count} host(s)…",
    "bootstrap_done":
        "Foundation in place ({playbook}). The labs can now assume it.",
    "bootstrap_a_jour":
        "Foundation already in place and unchanged: nothing to replay.",
    "hote_en_double":
        "meta.yml declares the host {name} twice (infra.hosts and "
        "infra.optional_hosts share one namespace): provision would fail.",
    "bootstrap_absent":
        "meta.yml declares infra.bootstrap and the file is not there: {path}",
    "bootstrap_oublie":
        "The catalog's foundation is forgotten: the next provision will lay it "
        "down again.",
    "bootstrap_hors_depot":
        "infra.bootstrap must stay inside the catalog: {path} does not",
    "bootstrap_echoue":
        "The catalog's foundation failed: {error}",
    "bootstrap_echoue_suite":
        "The machines are up, and they are not usable as they stand: the labs "
        "assume this foundation. Read the play above, then replay it with "
        "dsoxlab provision --bootstrap.",
    "opt_provision_host":
        "Target a single VM (fqdn from meta.yml). Repeatable. When omitted, "
        "applies the whole plan. Shared resources (network, base images) are "
        "handled by Terraform in cascade.",
    "opt_destroy_host":
        "Restrict the Terraform target to one fqdn from meta.yml. Repeatable. "
        "WARNING: Terraform also destroys everything that depends on the target, "
        "so this option does NOT isolate one VM from the others. To recover a "
        "single machine, prefer a full destroy + provision.",
    "opt_yes":      "Confirm without asking",
    "opt_filter_lab": "Filter by lab",

    # ── Command help strings ──────────────────────────────────────────────────
    "cmd_use_help":      "Sets the active context (section and/or default level). Use --reset to clear it.",
    "cmd_use_arg":       "Active context: section or section/level (e.g.: linux, linux/l1, ansible/l2)",
    "opt_use_reset":     "Clear the active context.",
    "opt_lang":          "Language for lab content (e.g.: en, fr). Overrides auto-detection.",
    "opt_target":        "Default execution target name (must match runtime.targets[].name in lab.yaml).",
    "opt_run_target":    "Execution target for this run (overrides --target from 'use'). Must match a runtime.targets[].name.",
    "opt_run_immersive": "Open a local Zellij workspace with course, challenge, checks and terminal (beta).",
    "immersive_missing": "Zellij is missing. Install it with: dsoxlab doctor --fix --zellij (no sudo), or run without --immersive.",
    "immersive_plugin_missing": "The local WASM plugin specified by DSOXLAB_ZELLIJ_PLUGIN is missing. Check the path or unset the variable.",
    "immersive_plugin_invalid": "The plugin file does not have a valid WebAssembly header.",
    "immersive_nouveau_terminal": "Terminal 2",
    "immersive_console_wsl":
        "WSL without Windows Terminal: the standard Windows console draws emoji as "
        "boxes and may print raw text. Windows Terminal is recommended "
        "(F9 opens a second terminal, F10 quits).",
    "immersive_nested": "Leave the existing Zellij session before running --immersive.",
    "immersive_tty": "Immersive mode requires an interactive terminal.",
    "tui_missing": "Zellij is missing. Install it with: dsoxlab doctor --fix --zellij (no sudo). Every lab also works without it: dsoxlab start <lab>.",
    "tui_nested": "Leave the existing Zellij session before running dsoxlab tui.",
    "tui_zellij_trop_ancien": "Zellij {version} is too old for the learning workspace: {minimum} minimum. dsoxlab doctor --fix --clients installs the right version.",
    "immersive_zellij_trop_ancien": "Zellij {version} is too old for --immersive: {minimum} minimum. dsoxlab doctor --fix --clients installs the right version.",
    "detail_zellij_trop_ancien": "zellij {version}, too old: {minimum} minimum",
    "detail_zellij_illisible": "unreadable zellij version: {sortie}",
    "tui_nested_sans_espace": "The learning workspace is not open: leave this Zellij session, then run dsoxlab tui.",
    "tui_deja_dans_l_espace": "You are already in the learning workspace: back to the dashboard.",
    "tui_tty": "The learning workspace requires an interactive terminal.",
    "immersive_invalid_argument": "An argument contains control characters incompatible with KDL.",
    "immersive_vm_only": "Immersive mode does not support this lab's runtime: run it without --immersive.",
    "immersive_challenge": "Challenge",
    "immersive_course": "Course",
    "immersive_check": "Check - Enter to run",
    "immersive_terminal": "SSH - F6 column / F7 F8 panel / F10 quit",
    "immersive_local_terminal": "Local terminal - F6 column / F7 F8 panel / F10 quit",
    "immersive_failed": "Zellij exited with code {code}. The lab remains ready; you can use the normal CLI.",
    "opt_check_target":  "Target to validate against (overrides the session target). Must match a runtime.targets[].name: the tests run on that host.",
    "unknown_target":    "Unknown target '{target}' for this lab. Declared targets: {declared}.",
    "run_cible_non_montee": "This lab targets {hosts}, which is not running: it was not brought up (a provision limited with --host, or not enough memory for the whole catalogue). Nothing was played.\nBring it up, then run the lab again:\n  {command}",
    "run_machine_autre_clone": "{host} was brought up from {source}, whose SSH key is not the one of this catalogue ({here}): dsoxlab cannot connect to it. Nothing was played.",
    "run_machine_autre_clone_gestes": "Either play the lab from the catalogue that owns the machine:\n  cd {source} && dsoxlab start {lab_id}\nor remove the machine from there, then start again from here:\n  dsoxlab destroy --lab-home {source}",
    "infra_not_provisioned": "This lab needs a VM, and none is running: the lab infrastructure is not provisioned.\nBring it up first:\n  dsoxlab provision",
    "cmd_list_labs_help":"List all available labs (filtered by active context if set).",
    "cmd_progress_help": "Show progression by bloc (labs completed, average score, challenges and capstones).",
    "cmd_next_help":     "Recommend the next lab or challenge to complete in the active context.",
    "cmd_show_help":     "Show details and status of a lab.",
    "cmd_show_arg":      "Lab identifier (e.g.: l1-01-navigation-fichiers)",
    "cmd_guide_help":    "Show the URL of the lab's online guide.",
    "cmd_guide_arg":     "Lab identifier (optional if a lab is active)",
    "cmd_guide_opt_print": "Print the URL. Kept for scripts: it is what the command does by default.",
    "guide_opening":     "Opening the guide for {lab_id} in your browser…",
    "guide_no_url":      "Lab {lab_id} declares no doc_url: no guide to open.",
    "guide_no_browser":  "No browser could be opened. Copy the URL above.",
    "workspace_external_invalid": "Enter an HTTPS Git URL without inline credentials, query parameters or fragment.",
    "workspace_external_url": "HTTPS Git URL (empty to cancel): ",
    "workspace_external_trust": "A catalogue can run code on your machine when you play its labs. Only install catalogues you trust.",
    "workspace_external_confirm": "Install this catalogue? [yes/no] ",
    "workspace_update_failed": "Catalogue update failed.",
    "workspace_update_all_counts": "Updates completed: {updated} successful, {skipped} skipped (active lab), {failed} failed.",
    "workspace_update_unmeasured": "Catalogue updated; lab inventory unavailable.",
    "workspace_update_counts": "Catalogue updated: {added} new, {removed} removed, {total} available.",
    "workspace_setting_value": "New value for {setting} (empty to cancel): ",
    "workspace_target_required": "Choose a valid execution target.",
    "workspace_unmanaged": "Unmanaged catalog",
    "workspace_finish_first": "Clean or finish the active lab first",
    "workspace_lab_missing": "Lab no longer available",
    "workspace_resume_first": "This lab is already active: resume it",
    "workspace_no_preparation": "No matching preparation",
    "workspace_cli_recover": "Use the CLI to recover the active environment",
    "workspace_guide_restricted": "External resources are restricted",
    "workspace_bad_action": "Unsupported workspace action",
    "workspace_catalog_missing": "Catalog no longer available",
    "workspace_installed": "Catalog already installed",
    "workspace_install_first": "Install the catalog first",
    "workspace_no_portal": "Catalog has no supported portal",
    "workspace_login_first": "Log in to this portal first",
    "workspace_bad_request": "Invalid handoff",
    "workspace_confirm_remove": "Remove catalog and its local files? [yes/no] ",
    "workspace_cancelled": "Cancelled",
    "workspace_exit": "{action}: exit {code}",
    "workspace_return": "Press Enter to return to the learning workspace",
    "workspace_plugin_required": "DSOXLab WASM plugin required; install the packaged build.",
    "workspace_refused": "Action refused: {detail}",
    "workspace_bad_receipt": "Push receipt unavailable",
    "workspace_push_failed": "Push failed ({code})",
    "workspace_push_written": "Push confirmed: {added} added, {duplicates} duplicates, {excluded} excluded, {total} on portal",
    "workspace_push_current": "Already up to date: {added} added, {duplicates} duplicates, {excluded} excluded, {total} on portal",
    "cmd_tui_help": "Open the interactive learning workspace (catalogs, labs and account). Beta.",
    "cmd_start_help":
        "Play a lab end to end: context, prerequisites, infrastructure if needed, "
        "then the session. Every step is announced with the single command that "
        "replays it alone.",
    "cmd_start_arg":
        "Lab id. Omitted, the lab `next` suggests in the active section.",
    "start_plan":
        "[bold]Starting {lab_id}[/bold]: {total} steps, each announced with its "
        "own command.",
    "start_step":
        "\n[bold cyan]▶ {number}/{total} · {name}[/bold cyan]  [dim]({command})[/dim]",
    "start_step_context":  "active context",
    "start_step_deps":     "prerequisites",
    "start_step_infra":    "infrastructure",
    "start_step_lab":      "preparation and session",
    "start_step_failed":
        "Step {number}/{total} ({name}) failed. Nothing beyond it was attempted.",
    "start_step_retry":
        "Replay that step alone: {command}",
    "start_context_set":   "  section set to « {section} »",
    "start_context_already":
        "  already on « {section} », nothing to set",
    "start_deps_ok":       "  {count} required checks, all green",
    "start_deps_failing":  "  missing: {components}",
    "start_deps_remede":   "    to fix it: {command}",
    "start_cle_ssh_creee": "  catalogue SSH key created: {path}",
    "start_cle_ssh_echec": "  the catalogue SSH key could not be created: {detail}",
    "start_infra_already":
        "  already provisioned: the declared hosts have addresses, nothing to "
        "build again",
    "start_suggested":
        "No lab named, so taking the one `next` suggests: {lab_id}",
    "start_no_suggestion":
        "Every lab of the active section already has a score: nothing to start. "
        "Name a lab to replay it, or widen the context with `dsoxlab use`.",
    "cmd_run_help":      "Prepare and start the lab environment.",
    "cmd_resume_help": "Resume the last prepared lab without running its setup again.",
    "resume_missing_workdir": "The working directory is missing. No automatic recovery.",
    "resume_missing_infra": "The prepared Terraform state is missing.",
    "resume_no_preparation": "No compatible active preparation. Start a lab with dsoxlab start or run.",
    "resume_environment_changed": "The prepared environment has changed. Resume refused to protect your work.",
    "resume_provider_changed": "The provider has changed. Select the original provider: {provider}.",
    "resume_services_stopped": "Unavailable services: {services}. No automatic restart.",
    "resume_marker_error": "Cannot manage the resume marker: {detail}",
    "resume_hosts_unavailable": "Unavailable hosts: {hosts}. No automatic provisioning.",
    "resume_opening": "Resuming {lab_id} without setup.",
    "resume_session_failed": "The session exited with code {code}.",
    "cmd_run_arg":       "Lab identifier",
    "cmd_course_help":    "Display the whole course; --section, --next or --prev show one section at a time.",
    "cmd_course_arg":    "Lab identifier (optional if a lab is active in session)",
    "cmd_course_opt_section": "Section to display: number (1, 2 …) or id (navigation, permissions …).",
    "cmd_course_list":   "List all labs and show whether a course (README.md) is available.",
    "course_toc_title":  "Course: {title}",
    "course_toc_col_n":  "#",
    "course_toc_col_id": "Section ID",
    "course_toc_col_title": "Title",
    "course_toc_tip":    "Read a section: [bold]dsoxlab course {id} --section <n>[/bold]",
    "course_toc_deduit":
        "Table of contents inferred from the course headings. All at once: dsoxlab course {id} --all",
    "cmd_course_opt_next": "Go to the next section (increments saved position).",
    "audit_mission_sans_validation":
        "The mission does not say how to validate. Add: dsoxlab check <id>",
    "audit_aucun_test":
        "No test: nothing proves the work, and the score will always be zero.",
    "audit_asserts_sans_message":
        "{sans} of {total} assertions carry no message: the learner will see "
        "which tests fail, and nothing about what to fix.",
    "audit_messages_melanges":
        "Only {bilingues} of {total} assertion messages carry both languages: "
        "the other failures speak one language to every learner. The catalog's "
        "conftest.py provides message(en=..., fr=...).",
    "audit_tests_illisibles":
        "The test file is not valid Python, so nothing could be counted and "
        "pytest will not load it either: {raison}",
    "audit_cours_absent":
        "No course (README.md): the mission arrives with nothing to prepare it.",
    "audit_cours_indivisible":
        "{lignes} lines of course that even automatic splitting cannot open: "
        "add headings, or a course.yaml.",
    "audit_aucun_indice":
        "No hint (challenge/hints.yaml): a stuck learner has only the solution or giving up.",
    "audit_titre": "What a learner will not work out alone",
    "audit_colonne_lab": "Lab",
    "audit_colonne_constat": "Finding",
    "audit_rien_a_signaler":
        "All {count} labs examined give the learner what the work requires.",
    "audit_resume":
        "{labs} labs examined: {manques} missing, {attentions} worth attention.",
    "audit_resume_assertions":
        "{total} assertions: {sans} without a message, {monolingues} in one "
        "language, {bilingues} in both.",
    "audit_helper_injoignable":
        "{count} bilingual message(s) cannot run: the `message` name is not "
        "imported in the module, or a local variable of the same name hides it. "
        "The test file loads and pytest collects it; the learner is the first to "
        "find out, as a Python traceback instead of the message.",
    "audit_suite_export":
        "Teaching relevance cannot be measured: to have it reviewed, "
        "dsoxlab instructor audit --export dossier.md",
    "audit_export_ecrit": "Review dossier written to {path} ({lignes} lines)",
    "audit_dossier_titre": "Review dossier for a dsoxlab catalog",
    "audit_dossier_intro":
        "This dossier gathers {count} labs, each with its course, its mission and "
        "its tests, in the order a learner meets them. It passes no judgement: it "
        "exists so that a review can.",
    "audit_dossier_niveau": "Level",
    "audit_dossier_runtime": "Runtime",
    "audit_dossier_competences": "Target skills",
    "audit_dossier_cours": "The course",
    "audit_dossier_mission": "The mission",
    "audit_dossier_tests": "What the tests require",
    "audit_dossier_vide": "(missing)",
    "cmd_instructor_audit_help":
        "What a learner will not work out alone in this catalog.",
    "opt_audit_export":
        "Write a review dossier (course, mission, tests) to this file.",
    "course_section_ouverture": "Opening",
    "cmd_course_opt_all":
        "Show the whole course at once (the default since 0.9.10; kept for scripts).",
    "cmd_course_opt_prev": "Go to the previous section (decrements saved position).",
    "course_nav_progress": "Section {pos}/{total}",
    "course_nav_prev":     "← [bold]dsoxlab course {id} --prev[/bold]",
    "course_nav_next":     "→ [bold]dsoxlab course {id} --next[/bold]",
    "course_end_title":    "End of course: {id}",
    "course_end_body":     "You have read all [bold]{total}[/bold] sections.\n\nTime to test your skills: run [bold cyan]dsoxlab challenge {id}[/bold cyan] to tackle the challenge.",
    "course_section_not_found": "Section '{name}' not found. Use [bold]dsoxlab course {id}[/bold] to list available sections.",
    "course_section_file_missing": "Section file not found: {file}",
    "cmd_challenge_help": "Display the challenge mission for this lab (challenge/README.md).",
    "cmd_challenge_arg":  "Lab identifier (optional if a lab is active in session)",
    "cmd_hint_help":     "Show the next challenge hint (its cost lowers the maximum score you can reach).",
    "opt_hint_json": "Print the hint as a JSON document, for a viewer that asks before charging it",
    "opt_hint_info": "With --json: announce the next hint and its cost, and charge nothing",
    "hint_info_sans_json": "--info only makes sense with --json.",
    "cmd_hint_arg":      "Lab identifier (optional if a lab is active in session)",
    "cmd_check_help":    "Run tests, calculate score (hints deducted) and record result.",
    "cmd_check_arg":     "Lab identifier (optional if a lab is active in session)",
    "cmd_submit_help":   "Final submission: run tests, record score, then type 'exit' to leave the session.",
    "cmd_submit_arg":    "Lab identifier (optional if a lab is active in session)",
    "securite_identifiant_vide": "an empty value",
    "securite_identifiant_trop_long":
        "{length} characters, more than the {max} allowed",
    "securite_identifiant_caractere":
        "a forbidden character ({code}): a control, a direction override or a "
        "zero-width character",
    "export_identifiant_refuse":
        "Cannot export: {field} carries {reason}.",
    "export_identifiant_refuse_suite":
        "This document is meant to be handed to a portal, which will reject "
        "such an identifier. Fix it in the catalog rather than send something "
        "nobody can read: an id is 1 to 128 characters, with no control "
        "character, no direction override and no zero-width character.",
    "cmd_export_help":
        "Export every result as a JSON document, for reading elsewhere",
    "opt_export_json":
        "Accepted for consistency; this command always emits JSON",
    "opt_export_lab":
        "Only this lab's last recorded attempt, as the same document with "
        "count: 1",
    "opt_export_out":
        "Write the document to this file instead of standard output",
    "opt_export_force":
        "Overwrite the output file if it already exists",
    "remise_portail_declare":
        "Portal declared by this catalog:",
    "remise_rien_envoye":
        "Nothing has been sent by dsoxlab. Open or copy this link to add the "
        "result:",
    "remise_portail_refuse":
        "This catalog declares a learning portal that cannot be used: {reason}. "
        "No link is shown; dsoxlab export writes the same proof to a file.",
    "remise_charge_trop_grande":
        "The proof does not fit in a URL fragment ({size} characters, {max} "
        "allowed). Use dsoxlab export --lab <id> --out proof.json instead.",
    "preuve_sans_tentative":
        "No result recorded for {lab_id}: there is no proof to hand over yet. "
        "Run dsoxlab submit {lab_id} first.",
    "preuve_lab_validation":
        "{lab_id} defends a published guide and grades nobody: it produces no "
        "proof of practice.",
    "preuve_lab_brouillon":
        "{lab_id} is a draft (status: draft): it is not published, so its "
        "attempts produce no proof.",
    "export_fichier_existe":
        "{path} already exists.",
    "export_fichier_existe_suite":
        "A proof replaced in silence is a proof lost. Pass --force to overwrite "
        "it, or choose another name.",
    "export_fichier_lien":
        "{path} is a symbolic link: writing there would write somewhere you did "
        "not name.",
    "export_fichier_erreur":
        "Cannot write {path}: {error}",
    "export_fichier_ecrit":
        "{count} result(s) written to {path}",
    "cmd_scores_help":   "Show recorded scores history.",
    "cmd_reset_help":    "Reset the lab to its initial state (clean + restart).",
    "cmd_reset_arg":     "Lab identifier",
    "cmd_clean_help":    "Remove all resources created by the lab.",
    "cmd_clean_arg":     "Lab identifier",
    "cmd_validate_help":  "Check structure and metadata of all labs.",
    "cmd_doctor_help":    "Diagnose the environment (runtimes, tools, detected labs).",
    "opt_verbose":
        "Say what the engine is doing, on standard error. Repeatable: -v for information, -vv for full detail. It is a global option: it goes BEFORE the command (dsoxlab -v check <lab>).",
    "opt_debug":      "Same as -vv. The full log is written to ~/.local/state/dsoxlab/dsoxlab.log either way.",
    "opt_version_help":   "Show the dsoxlab version and exit.",
    "cmd_install_help":   "Deprecated: use `dsoxlab completion install`. Installs shell completion.",
    "cmd_demo_help":
        "Install a demonstration catalog and play a first lab, with nothing to "
        "clone and nothing to provision.",
    "opt_demo_force":
        "Reinstall over the existing one, losing the progress and answers "
        "already there.",
    "demo_installee":  "Demonstration catalog installed in {path}",
    "demo_deja_installee":
        "The demonstration catalog is already installed in {path}.",
    "demo_deja_installee_suite":
        "It may hold your progress and your answers, so nothing was touched.\n"
        "To pick it up: cd {path} && dsoxlab list-labs\n"
        "To start over: dsoxlab demo --force",
    "demo_echec":      "Cannot install: {error}",
    "demo_suite":
        "To get started, from any directory:\n"
        "  dsoxlab course {lab}\n"
        "  dsoxlab run {lab}\n"
        "Then, once the mission is done: dsoxlab check {lab}",
    "demo_repertoire":
        "The lab files live in {path}",

    # ── catalog: discover, install and locate a catalogue ───────────────────
    "cmd_lab_status_help":
        "Where the active lab stands: not started, ready, in progress, attempted, validated.",
    "arg_lab_id_optionnel":
        "Lab id. Defaults to the active lab.",
    "lab_state_not_started": "not started",
    "lab_state_not_started_detail":
        "Nothing is prepared yet. Start with: dsoxlab run {lab}",
    "lab_state_ready": "ready",
    "lab_state_ready_detail": "Environment prepared, untouched: {path}",
    "lab_state_in_progress": "in progress",
    "lab_state_in_progress_detail": "Work started in {path}",
    "lab_state_in_progress_vm":
        "Prepared; the work happens on the lab machine.",
    "lab_state_validated": "validated",
    "lab_state_validated_detail": "Score obtained: {score} / {max}",
    "lab_state_attempted": "attempted",
    "lab_state_attempted_detail":
        "Best score: {score} / {max}. No attempt has passed every check yet.",
    "lab_state_degraded": "degraded",
    "lab_state_docker_absent":
        "docker is not installed: this lab declares services and cannot be "
        "played as is",
    "lab_state_docker_muet":
        "the Docker engine does not answer: this lab declares services and "
        "cannot be played until it is back",
    "lab_state_degraded_detail":
        "A declared service is no longer running: {services}. "
        "Restart it with: dsoxlab run <lab>",
    "status_aucun_lab_actif":
        "No active lab in this catalog. Pick one: dsoxlab run <lab>",
    "status_voir_infra":
        "For the infrastructure state, it is now: dsoxlab infra status",
    "status_titre": "Lab state: {lab_id}",
    "status_hote_muet": "{fqdn}: {cause}",
    "cmd_infra_help": "Infrastructure commands for the catalog.",

    # ── new: scaffold a contract-compliant skeleton ─────────────────────────
    "provision_incomplet":
        "Some hosts did not answer within the allotted time: the "
        "infrastructure exists, but it is not usable as it stands.",
    "provision_incomplet_suite":
        "Run dsoxlab provision again: it resumes without recreating anything. "
        "If the delay is too short for this machine, raise it: "
        "DSOXLAB_HOST_READY_TIMEOUT=360 dsoxlab provision",
    "labs_table_colonnes_masquees":
        "{masquees} of {total} columns are hidden, for lack of width: "
        "dsoxlab list-labs --long shows them all.",
    "opt_labs_long":
        "Show every column, even when the terminal is too narrow.",
    "check_echecs_de_tests":
        "What is left to do, according to the tests:",
    'check_detail_epreuve_indisponible':
        'This is an exam: the test detail is not available, only the verdict per criterion.',
    "check_critere_non_satisfait": "not met",
    "check_critere_non_evalue": "not evaluated: check impossible",
    "check_critere_non_evalue_cause": "not evaluated: the test setup failed",
    "check_sortie_complete":
        "The full test output: dsoxlab -v check {lab_id}",
    "check_rien_mesure":
        "No test could be collected: nothing was measured, and nothing is "
        "recorded.",
    "check_rien_mesure_suite":
        "Look at the output above: a conftest.py that raises, an unreachable "
        "machine or a missing dependency stops pytest from starting. This is "
        "not a failed exercise.",
    "cmd_new_help":
        "Scaffold a catalog or a lab that matches the contract, ready to fill.",
    "cmd_new_catalog_help":
        "Scaffold an empty but complete catalog: meta.yml, labs/, ssh/, conftest.py, "
        "CI and release workflows, pre-commit, governance files and its own tests.",
    "cmd_new_lab_help":
        "Scaffold a lab, discovered by the next list-labs.",
    "arg_new_id": "Id, lowercase, no spaces.",
    "opt_new_dans": "Directory to create the catalog in. Defaults to the current one.",
    "opt_new_github":
        "GitHub owner (account or organization) of the repository <owner>/<id>. "
        "Used by the README badges and the RELEASING commands.",
    "opt_new_runtime":
        "Lab runtime: shell (local workshop) or vm (dedicated machine).",
    "scaffold_catalogue_cree": "Catalog '{name}' created in {path}",
    "scaffold_socle_pose":
        "{count} files written: the reference README in both languages, the "
        "governance documents, a conftest.py with the bilingual message() "
        "helper, the CI with the security chain (zizmor, actionlint, poutine, "
        "pre-commit parity, CodeQL), the release, Scorecard and Plumber "
        "workflows behind the README badges, Dependabot, CODEOWNERS, issue "
        "templates and the repository guardrails.",
    "scaffold_licence_posee":
        "LICENSE is CC BY 4.0, the licence of the collection. Replace the file "
        "if your catalog uses another one: GitHub only recognises a licence "
        "from its bare official text.",
    "scaffold_lab_section":
        "Added to section '{section}' of meta.yml. That position is the "
        "teaching order, which 'dsoxlab next' follows.",
    "scaffold_lab_sans_section":
        "meta.yml was not in a recognised shape: the lab is NOT listed in any "
        "section. It is playable, but it has no place in the progression. Add "
        "its path under a sections[].labs[] entry.",
    "scaffold_catalogue_suite":
        "To get started:\n"
        "  cd {path}\n"
        "  uv lock               # the lockfile, checked by a hook on commit\n"
        "  dsoxlab new lab <id>\n"
        "  dsoxlab validate-structure",
    "scaffold_lab_cree": "Lab '{name}' created in {path} ({runtime})",
    "scaffold_lab_suite":
        "It already matches the contract, and its tests fail until they are "
        "written:\n"
        "  dsoxlab list-labs\n"
        "  dsoxlab validate-structure\n"
        "Then fill challenge/README.md, and challenge/tests/test_functional.py.",
    "scaffold_id_invalide":
        "'{name}' cannot be used as an id: lowercase letters, digits, dot, "
        "dash and underscore only.",
    "scaffold_github_invalide":
        "'{name}' cannot be a GitHub owner: letters, digits and single dashes "
        "only, 39 characters at most, no dash at either end.",
    "scaffold_github_a_remplacer":
        "No --github given: the README badges and the RELEASING commands use "
        "the placeholder <owner>. Replace it with the GitHub account or "
        "organization that will host {name}, or create the catalog again with "
        "--github <owner>.",
    "scaffold_existe_deja":
        "{path} already exists. Pick another id, or remove that directory: "
        "a skeleton never overwrites work.",
    "scaffold_runtime_inconnu":
        "Unknown runtime '{name}'. Possible values: {connus}.",
    "scaffold_hors_catalogue":
        "{path} is not a catalog: no meta.yml at its root. Move into a "
        "catalog, or create one: dsoxlab new catalog <id>",

    "cmd_catalog_help":
        "Discover, install and update lab catalogues.",
    "cmd_catalog_list_help":
        "List known catalogues and the ones installed.",
    "cmd_catalog_add_help":
        "Install a catalogue by name, or by its repository URL.",
    "cmd_catalog_update_help":
        "Update an installed catalogue (all of them if none is named).",
    "cmd_catalog_remove_help":
        "Remove an installed catalogue.",
    "arg_catalog_reference":
        "Id from the manifest (dsoxlab catalog list), or a git repository URL.",
    "arg_catalog_id":
        "Id of an installed catalogue.",
    "cmd_catalog_use_help":
        "Choose the active catalogue, the one used outside its directory.",
    "opt_catalog_force":
        "Reinstall over an existing catalogue (any work in it is lost).",
    "catalog_titre_connus": "Known catalogues",
    "catalog_titre_installes": "Installed catalogues",
    "catalog_col_id": "Id",
    "catalog_col_description": "Description",
    "catalog_col_depot": "Repository",
    "catalog_col_chemin": "Path",
    "catalog_col_actif": "Active",
    "catalog_aucun_installe":
        "No catalogue installed. Install one: dsoxlab catalog add <id>",
    "catalog_installation": "Installing {name} from {url}…",
    "catalog_installe":
        "Catalogue '{name}' installed in {path}, and made active.",
    "catalog_collections_manquantes":
        "This catalog needs Ansible collections that are not installed: {names}",
    "catalog_collections_geste":
        "Install them before running a lab: {command}",
    "catalog_installe_suite":
        "It is usable from any directory:\n"
        "  dsoxlab list-labs\n"
        "  dsoxlab next",
    "catalog_actif_defini": "Active catalogue: '{name}' ({path})",
    "catalog_retire": "Catalogue '{name}' removed ({path}).",
    "catalog_a_jour": "Catalogue '{name}' is up to date.",
    "catalog_mis_a_jour": "Catalogue '{name}' updated: {detail}",
    "catalog_inconnu":
        "Unknown catalogue '{name}'. List them with dsoxlab catalog list, "
        "or pass its repository URL.",
    "catalog_absent":
        "No catalogue '{name}' installed. See: dsoxlab catalog list",
    "catalog_deja_installe":
        "Catalogue '{name}' is already installed in {path}. "
        "Update it (dsoxlab catalog update {name}), or reinstall with --force, "
        "which loses the progress and the work it holds.",
    "catalog_git_absent":
        "git is missing: 'catalog add' clones a repository and cannot work "
        "without it. Install it, then run the command again.",
    "catalog_clone_echec":
        "Cloning {url} failed:\n{detail}",
    "catalog_sans_meta":
        "Repository {url} has no meta.yml at its root: it is not a dsoxlab "
        "catalogue.",
    "catalog_id_invalide":
        "'{name}' cannot be used as a catalogue id.",
    "catalog_update_echec":
        "Updating '{name}' failed:\n{detail}",

    "cmd_support_help":
        "Produce an anonymised diagnostic report, ready to paste into an issue.",
    "opt_support_log_lines":
        "How many log lines to include (0 to include none).",
    "support_hint":
        "Paste this report into your issue. It carries no personal path, no "
        "public address and no machine name.",
    "opt_support_issue":
        "Open a prefilled issue in the repository that should receive it.",
    "opt_support_print":
        "Print the issue URL instead of opening a browser (useful over SSH).",
    "opt_support_engine":
        "Report against the dsoxlab engine, whichever lab is active.",
    "opt_support_catalog":
        "Report against the lab catalogue rather than the engine.",
    "issue_json_exclusif":
        "--json and --issue cannot be combined: one prints a document, the "
        "other opens a browser.",
    "issue_cible_ambigue":
        "--engine and --catalog cannot be combined: pick the repository that "
        "should receive the issue.",
    "issue_print_sans_issue":
        "--print only means something together with --issue.",
    "issue_sans_destination":
        "No issue address is known for this catalogue. Declare "
        "repo.issues_url in its meta.yml, or pass --engine to report a defect "
        "of the tool itself.",
    "issue_destination":
        "Issue headed for {depot} ({cible}), address read from {origine}.",
    "issue_cible_moteur":            "the engine",
    "issue_cible_catalogue":         "this catalogue",
    "issue_origine_paquet":          "the package metadata",
    "issue_origine_contrat":         "meta.yml: repo.issues_url",
    "issue_origine_remote":          "the git remote",
    "issue_repli_sans_journal":
        "The URL was too long: the log lines were left out of it. Paste them "
        "by hand from the report above if they matter.",
    "issue_repli_vide":
        "The report does not fit in a URL: the form opens empty, and the "
        "report printed above is to be pasted by hand.",
    "issue_confirmer":               "Open an issue on {depot} in your browser?",
    "issue_abandon":                 "Nothing was opened, and nothing was sent.",
    "issue_sans_navigateur":
        "No browser could be opened: copy the URL above.",
    "cmd_fullhelp_help":  "Show the complete platform guide (concepts, workflow, commands).",
    "cmd_provision_help": "Provision the lab infrastructure (terraform apply on the current provider).",
    "cmd_destroy_help":   "Destroy the lab infrastructure (terraform destroy), including machines left outside the state.",
    # ── infra stop / pause / start : sans détruire (issue #405) ──────────────
    "cmd_infra_stop_help":
        "Shut the catalogue's machines down cleanly, without destroying them: disks kept, memory freed.",
    "cmd_infra_pause_help":
        "Freeze the catalogue's machines: the CPU is freed, the memory stays in use.",
    "cmd_infra_start_help":
        "Start the catalogue's stopped machines again, and resume the frozen ones.",
    "opt_alim_host":
        "Only target this machine (a name from infra.hosts). Repeatable.",
    "opt_alim_force":
        "Cut the power of a machine that did not shut down in time. Deletes nothing.",
    "opt_alim_timeout":
        "Time allowed for a clean shutdown, in seconds.",
    "alim_provider_non_pris_en_charge":
        "Provider {provider} has no local hypervisor to drive: stop, pause and start only apply to kvm and incus.",
    "alim_hote_inconnu":
        "Host not declared in this catalogue: {hosts}. Declared hosts: {declared}.",
    "alim_hyperviseur_injoignable":
        "The {provider} hypervisor does not answer, the machines' state is unknown: {cause}",
    "alim_aucune_machine":
        "No machine of {repo} exists on the hypervisor: nothing to do.",
    "alim_debut_stop":
        "Stopping {count} {provider} machine(s)…",
    "alim_debut_pause":
        "Freezing {count} {provider} machine(s)…",
    "alim_debut_start":
        "Starting {count} {provider} machine(s)…",
    "alim_fait_stop":
        "{host}: stopped",
    "alim_fait_pause":
        "{host}: frozen",
    "alim_fait_start":
        "{host}: started",
    "alim_deja_stop":
        "{host}: already stopped",
    "alim_deja_pause":
        "{host}: already frozen",
    "alim_deja_start":
        "{host}: already running",
    "alim_ignoree_pause":
        "{host}: not running, nothing to freeze",
    "alim_coupee":
        "{host}: did not shut down in {delai} s, power cut (disks intact)",
    "alim_echec":
        "{host}: {cause}",
    "alim_echec_delai":
        "{host}: did not shut down in {delai} s",
    "alim_conseil_force":
        "To cut the power of these machines: dsoxlab infra stop --force. Disks are not touched.",
    "alim_conseil_stop":
        "Disks kept. To start again: dsoxlab infra start.",
    "alim_conseil_pause":
        "Memory stays in use. To free it: dsoxlab infra stop. To resume: dsoxlab infra start.",
    "alim_conseil_start":
        "dsoxlab infra status tells when they answer over SSH.",
    "opt_alim_all":
        "Target every machine of the catalogue. Without --all, name at least one machine with --host.",
    "alim_cible_requise":
        "Which machines? Name them with --host (repeatable), or target them all with --all: dsoxlab infra {action} --all",
    "alim_cible_ambigue":
        "--host and --all exclude each other: name machines, or target them all, not both.",
    # ── infra resources: the resources of this computer (issue #443) ───────
    "cmd_infra_resources_help":
        "The machines and containers dsoxlab runs on this computer, their state and their memory. Read-only.",
    "ressources_intro":
        "What dsoxlab runs on this computer, all catalogs together.",
    "ressources_source_kvm": "KVM machines",
    "ressources_source_incus": "Incus instances",
    "ressources_source_docker": "Service containers",
    "ressources_source_absente": "Not installed on this computer.",
    "ressources_source_non_mesuree": "Not measured: {detail}",
    "ressources_source_vide": "No dsoxlab resource.",
    "ressources_raison_delai": "the command did not answer in time",
    "ressources_raison_code": "the command failed (code {code})",
    "ressources_raison_illisible": "the answer cannot be read",
    "ressources_col_nom": "Resource",
    "ressources_col_catalogue": "Catalog",
    "ressources_col_etat": "State",
    "ressources_col_allouee": "Memory allocated",
    "ressources_col_occupee": "Memory used",
    "ressources_catalogue_inconnu": "unknown",
    "ressources_etat_en_cours": "running",
    "ressources_etat_en_pause": "paused",
    "ressources_etat_arrete": "stopped",
    "ressources_taille_gio": "{valeur} GiB",
    "ressources_taille_mio": "{valeur} MiB",
    "ressources_taille_kio": "{valeur} KiB",
    "ressources_non_mesure_court": "not measured",
    "ressources_titre_poste": "Computer memory",
    "ressources_poste":
        "Total: {total} · available: {disponible} · used by dsoxlab: {dsoxlab}",
    "ressources_cpu_charge":
        "CPU: {cpu} % · one-minute load: {charge} for {coeurs} cores",
    "ressources_disque": "Disk {libelle}: {utilise} of {total} ({pct} %)",
    "ressources_action_refusee": "Action refused on the resource {ident}.",
    "ressources_action_introuvable": "The resource {ident} no longer exists: refresh the list.",
    "ressources_action_origine":
        "Cannot find the catalog that provisioned {ident}: dsoxlab infra origin {ident} says why.",
    "ressources_lecture_seule":
        "This command stops and removes nothing. The Resources window of the learning workspace does, one resource at a time; on the command line, `dsoxlab infra stop` and `dsoxlab destroy`, from the catalog concerned.",

    # ── infra origin : d'ou vient une machine (issue #345) ────────────────────
    "cmd_infra_origin_help":
        "Where a provisioned resource comes from: which catalog, and the directory it was provisioned from. Read-only.",
    "arg_infra_origin":
        "Name or UUID of the resource (a libvirt domain, an Incus instance). Omit it with --all.",
    "opt_infra_origin_provider":
        "Only look at this provider (kvm, incus). Useful when two providers hold a same-named machine.",
    "opt_infra_origin_all":
        "Every resource recorded on this machine, all catalogs together.",
    "infra_origin_sans_cible":
        "Name a resource, or ask for all of them with --all.",
    "infra_origin_rien_de_consigne":
        "Nothing recorded yet: no provision has run since dsoxlab started keeping provenance, or every resource has been destroyed since.",
    "infra_origin_inconnue":
        "No recorded origin for « {resource} ».",
    "infra_origin_inconnue_suite":
        "It may have been provisioned before dsoxlab recorded provenance, or by something else. dsoxlab infra origin --all lists what is known.",
    "infra_origin_homonymes":
        "{count} resources carry this name: they are not the same machine. --provider narrows it down.",
    "provenance_titre":           "Origin: {resource}",
    "provenance_field_resource":  "[bold]Resource:[/bold]     ",
    "provenance_field_provider":  "[bold]Provider:[/bold]     ",
    "provenance_field_catalog":   "[bold]Catalog:[/bold]      ",
    "provenance_field_path":      "[bold]Source dir:[/bold]   ",
    "provenance_field_path_state": "[bold]Path state:[/bold]  ",
    "provenance_field_when":      "[bold]Provisioned:[/bold]  ",
    "provenance_field_project":   "[bold]Project:[/bold]      ",
    "provenance_field_uuid":      "[bold]UUID:[/bold]         ",
    "provenance_field_state":     "[bold]Terraform:[/bold]    ",
    "provenance_field_source":    "[bold]Read from:[/bold]    ",
    "provenance_path_present":    "present",
    "provenance_path_absent":     "gone (the path is the one recorded at provisioning time, and is never rewritten)",
    "provenance_source_index":    "the local index",
    "provenance_source_ressource": "the resource itself (no local index needed)",
    "provenance_piste":
        "A catalog declaring the same id sits at {path}. Nothing proves it is the same clone.",
    "cmd_status_help":    "Check SSH connectivity to all hosts declared in meta.yml, and name the cause when one stays silent.",
    "cmd_ssh_help":       "Open an interactive SSH session on a lab host.",
    "cmd_ssh_arg":        "Host name or short alias (e.g.: alma-rhcsa-1, ubuntu-lfcs-1)",

    # ── provider resolution ───────────────────────────────────────────────────
    "provider_required":      "This command needs an infrastructure provider, and this repository declares several ({candidates}) with none active.\nPick one:\n  dsoxlab use --provider {first}   (persisted)\n  DSOXLAB_PROVIDER={first} dsoxlab <command>   (one-shot)",
    "provider_none_declared": "No infrastructure provider declared in meta.yml (infra.provider). This command needs one.",
    "section_unknown":
        "Unknown section: \"{name}\". The catalog would come out empty.\n"
        "Lab sections in this catalog: {sections}.\n"
        "To see everything: dsoxlab use --reset",
    "level_unknown":
        "No lab of section \"{section}\" has level \"{name}\". The catalog would come out empty.\n"
        "Levels of this section: {levels}.\n"
        "To see everything: dsoxlab use --reset",
    "provider_not_a_section": "'{name}' is an infrastructure provider, not a catalog section.\nTo activate it:\n  dsoxlab use --provider {name}",
    "provider_unknown":       "Unknown provider '{name}' for this repository. Candidates: {candidates}",

    # ── provision / destroy / status / ssh ────────────────────────────────────
    "provision_no_meta":   "No meta.yml found in {root}. Are you in a dsoxlab repository?",
    "host_unknown":        "Unknown host: '{fqdn}'. Known hosts: {known}.",
    "terraform_target":    "Terraform target: {hosts} ({count} resources)",

    # ── progress bars ────────────────────────────────────────────────────────
    "progress_collecting":     "Collecting tests…",
    "progress_playbook_running": "Running {playbook}…",
    "progress_tf_init":        "Terraform init…",
    "progress_planning":       "Planning…",
    "progress_tests_running":  "Tests: {lab_id}",
    "progress_tests_done":     "Tests {lab_id} finished",
    "progress_ansible_task":   "Task: {task}",
    "progress_playbook_done":  "{playbook} complete",
    "progress_tf_init_done":   "Terraform init complete",
    "progress_action_done":    "{action} complete",
    "progress_nothing_to_do":  "Nothing to do",
    "provision_starting":  "Provisioning infrastructure (provider: {provider})…",
    "provision_no_ssh_key": "Lab SSH key missing: {path}\nWithout it, cloud keypair would be empty and VMs unreachable.\nRun first: dsoxlab instructor bootstrap",
    "provision_done_cible":
        "Provisioning complete: {count} targeted host(s) out of {total} declared are "
        "ready. The others were not brought up, so they were not checked.",
    "provision_done":      "Provisioning complete: {count} host(s) ready.",
    "provision_failed":    "Provisioning failed: {error}",
    "push_invite_saved": "Your attempt is saved on this machine.",
    "push_invite_where": "To find it in My learning, on the site:",
    "push_invite_cmd_login": "  dsoxlab login     # once, if needed",
    "push_invite_cmd_push": "  dsoxlab push",
    "push_invite_dry_run": "To see first what would be sent: dsoxlab push --dry-run",
    "push_invite_nothing_sent": "No result is sent without your action.",
    "provision_autostart_refused":
        "Could not set the start with the host of {host}: {error}\n"
        "The machine may start on its own at the next reboot of the host. "
        "Check with: virsh dominfo {host}",
    "provision_autostart_virsh_unreachable":
        "Could not set the start with the host of the machines, virsh did not "
        "answer: {error}\nThey may start on their own at the next reboot of the "
        "host. Check with: virsh list --autostart",
    "provision_lease_refused":
        "DHCP lease refused for {host} ({mac}): {error}\n"
        "Without it, the host will get no IP and will later show up as "
        "unreachable.",
    "provision_provider_conflict": "Cannot provision on '{current}': provider '{others}' still has active lab infrastructure.\nincus and KVM share the lab's network name and subnet, so they can't run at the same time.\nFinish or tear down the other one first:\n  DSOXLAB_PROVIDER={other} dsoxlab destroy",
    "provision_waiting_ssh": "Waiting for hosts to become reachable (SSH + cloud-init)…",
    "provision_waiting_ssh_host": "Waiting for {host} (SSH + cloud-init), attempt {attempt}…",
    "provision_ssh_timeout": "Host readiness timed out: {error}\nThe VM may still be booting: retry `dsoxlab run` in a moment.\nOn a modest machine, booting several VMs at once saturates the CPU and overruns this delay. Raise it:\n  DSOXLAB_HOST_READY_TIMEOUT=360 dsoxlab provision",
    "confirm_destroy":
        "Destroy the whole {provider} infrastructure? "
        "All VM data will be lost",
    "difficulty_beginner":     "beginner",
    "difficulty_intermediate": "intermediate",
    "difficulty_advanced":     "advanced",
    "update_available":
        "\n[dim]A newer version of dsoxlab is available: "
        "{latest} (you have {current}).\n"
        "Upgrade with: uv tool upgrade dsoxlab[/dim]",
    "destroy_host_not_isolated":
        "Warning: Terraform also destroys everything that depends on the target. "
        "Host targeting therefore does not isolate one VM from the others. To "
        "recover an unreachable machine, prefer \"dsoxlab destroy\" then "
        "\"dsoxlab provision\": the whole park is rebuilt from scratch.",
    "destroy_starting":    "Destroying infrastructure (provider: {provider})…",
    "ssh_fragment_failed":  "SSH fragment not written: {error}. Connecting by machine name will not work.",
    "ssh_fragment_written": "Direct connection enabled: [bold]ssh <machine>[/bold] now works (fragment {path}).",
    "ssh_fragment_no_include": "SSH fragment written to {path}, but your ~/.ssh/config has no [bold]Include ~/.ssh/config.d/*.conf[/bold] line: add it at the top of the file, otherwise the fragment is never read.",
    "ssh_fragment_removed": "SSH fragment for [bold]{repo}[/bold] removed: it pointed at destroyed machines.",
    "hosts_file_written": "Machine names written to {path}: curl, ping and your browser resolve them too.",
    "hosts_file_failed": "Could not write the machine names to {path} ({error}): only ssh resolves them. Rerun [bold]dsoxlab provision[/bold] from a terminal, where sudo can ask for your password.",
    "hosts_file_conflict": "[bold]{name}[/bold] is already in {path}, outside the dsoxlab block, with another address. That line comes first and wins: remove it.",
    "hosts_file_removed": "Machine names of [bold]{repo}[/bold] removed from {path}.",
    "hosts_file_remove_failed": "Could not remove the machine names from {path} ({error}): remove the [bold]# BEGIN dsoxlab[/bold] block by hand.",
    "destroy_done":        "Infrastructure destroyed.",
    "opt_destroy_optional_hosts": "Remove only the optional hosts (meta.yml: infra.optional_hosts) that labs have started. The catalogue's common hosts are not touched.",
    "run_optional_hosts": "This lab uses optional hosts that are not running yet: {hosts}. Starting them now; `clean` keeps them, `dsoxlab destroy --optional-hosts` removes them.",
    "destroy_optional_and_host": "--optional-hosts and --host cannot be combined: the first one already names the machines to remove.",
    "destroy_optional_none": "No optional host is running: nothing to remove.",
    "confirm_destroy_optional": "Destroy the optional hosts {hosts}? Their data will be lost; the common hosts are kept",
    "destroy_optional_starting": "Removing the optional hosts: {hosts}…",
    "destroy_optional_done": "Optional hosts removed: {hosts}. The common hosts are still running.",
    "destroy_failed":      "Destruction failed: {error}",
    "snapshot_purge_done":
        "{count} snapshot overlay file(s) removed before destruction: Terraform "
        "does not know about them and would have left them behind.",
    "snapshot_purge_failed":
        "Snapshots could not be purged ({error}). If this infrastructure had "
        "any, their overlay files stay in the storage pool after destruction.",
    "status_no_hosts":     "meta.yml declares no hosts.",
    "status_no_key":       "SSH private key not found: {path}. Run 'dsoxlab instructor bootstrap' first.",
    "status_checking":     "Checking SSH connectivity on {count} host(s)…",
    "status_all_ok":       "All {count} hosts respond on SSH+sudo.",
    "status_partial":      "Only {ok}/{total} hosts respond on the {provider} infrastructure.",
    "status_via_bastion":  "Going through bastion {bastion} (private subnet)…",

    # ── status — machines left behind, and why a host stays silent ────────────
    "orphan_check_skipped":
        "Cannot ask the hypervisor which machines it holds ({error}). "
        "Machines left behind by a failed provisioning, if any, go undetected.",
    "provision_orphan_domains":
        "These machines already exist on the hypervisor but are absent from the "
        "Terraform state: {hosts}. A previous provisioning failed after defining "
        "them, so Terraform neither knows nor destroys them, and creating them "
        "again would fail on 'domain already exists'.",
    "bridge_name_too_long":
        "infra.network « {network} » produces the bridge « {bridge} » "
        "({length} characters). The Linux kernel accepts {limit}, so the network "
        "cannot start and every host would fail with « Numerical result out of "
        "range ».",
    "bridge_name_fix":
        "With this provider, infra.network must be at most {max_network} "
        "characters: « {suggestion} » would already fit, though a shorter name "
        "reads better. The bridge name is derived from the network name, which is "
        "why it appears nowhere in your file. A `bridge_name` under "
        "infra.providers.<provider> overrides that derivation.",
    "provision_orphan_fix":
        "Remove them, then run dsoxlab provision again: {cmd}",
    "destroy_orphan_domains":
        "Terraform destroyed what it knew about, but these machines are still "
        "defined on the hypervisor: {hosts}. A previous provisioning defined "
        "them without ever recording them in the state.",
    "confirm_destroy_orphans":
        "Remove them from the hypervisor? This cannot be undone",
    "destroy_orphan_removed":
        "Removed from the hypervisor: {hosts}",
    "destroy_orphan_kept":
        "Left in place. Remove them yourself, then run dsoxlab destroy again: {cmd}",
    "destroy_orphan_failed":
        "Could not remove {host}: {error}",
    "status_hypervisor_unavailable":
        "The hypervisor did not answer ({error}), so the diagnosis below only "
        "reflects what SSH says, not the state of the machines.",
    "status_provider_not_inspectable":
        "Provider '{provider}' exposes no machine state that can be queried from "
        "here: the diagnosis below only reflects what SSH says.",
    "status_cause_domain_absent":
        "no domain named '{host}' on the hypervisor: provisioning never created "
        "this machine. Run: dsoxlab provision",
    "status_cause_domain_not_running":
        "domain '{domain}' exists and is '{state}': the template starts it at "
        "boot, so it was stopped afterwards (out-of-memory killer, qemu crash, "
        "manual stop). Run: sudo virsh start {domain}",
    "status_cause_domain_stopped":
        "domain '{domain}' exists and is '{state}': it does not start with the "
        "host (infra.autostart is not true in meta.yml), so a host reboot is "
        "enough to leave it stopped. To start it: sudo virsh start {domain}",
    "status_cause_domain_no_lease":
        "domain '{domain}' is running but holds no DHCP lease: it is still "
        "booting, or its network did not come up. Watch it boot: "
        "sudo virsh console {domain}",
    "status_cause_booting":
        "domain '{domain}' is running and holds its address, but SSH is not open "
        "yet: the machine is still booting (on first boot, cloud-init must "
        "finish too). Wait a minute, then run dsoxlab infra status again.",
    "status_cause_ssh_refused":
        "something answers at {ip} and refuses the connection: the machine is up, "
        "sshd is not listening yet. Wait, then run dsoxlab infra status again.",
    "status_cause_unreachable":
        "nothing answers at {ip}: no machine holds this address right now. A "
        "machine that has just started has not taken it yet: wait a minute, "
        "then run dsoxlab infra status again.",
    "status_cause_ssh_timeout":
        "{ip} does not answer within the timeout: packets are being dropped "
        "(firewall) or the machine is frozen.",
    "status_cause_ssh_denied":
        "{ip} answers but refuses the key: the machine is up and its SSH account "
        "or key does not match the one this repository holds.",
    "status_cause_unknown":
        "SSH failed for a reason this diagnosis does not recognise: {reason}",
    "ssh_unknown_host":    "Unknown host: {host}. Available: {hosts}",
    "ssh_connecting":      "Connecting to {host} ({ip})…",
    "ssh_via_bastion":     "Connecting to {host} ({ip}) via bastion {bastion}…",

    # ── instructor (commandes formateur) ───────────────────────────────────────
    "cmd_instructor_help":            "Instructor commands (lab key generation, vault, hosts, ssh-config). Not for learners.",
    "cmd_instructor_bootstrap_help":  "Generate the lab SSH key (if missing) and check that terraform/ansible-runner are installed.",
    "bootstrap_key_exists":           "SSH key already present: {path}",
    "bootstrap_not_a_lab_repo":
        "{root} is not a lab repository: no meta.yml at its root.\n"
        "No key was generated: it would land in an arbitrary directory, "
        "outside of any .gitignore.\n"
        "Move into the lab repository, or point at it:\n"
        "  dsoxlab instructor bootstrap --lab-home /path/to/the-repo",
    "bootstrap_generating_key":       "Generating SSH ed25519 key: {path} (no passphrase)…",
    "bootstrap_key_created":          "SSH key created: {path}",
    "bootstrap_keygen_failed":        "ssh-keygen failed: {stderr}",
    "bootstrap_no_terraform":         "terraform not found in PATH. Install: https://developer.hashicorp.com/terraform/install",
    "bootstrap_terraform_ok":         "terraform: OK",
    "bootstrap_no_ansible_runner":    "ansible-runner not installed. Re-run: uv tool install --force --with ansible-runner dsoxlab",
    "bootstrap_ansible_runner_ok":    "ansible-runner: OK",

    # ── fullhelp content ────────────────────────────────────────────────────
    "fullhelp_title":   "dsoxlab: DevSecOps XL Labs",
    "fullhelp_concept": """\
[bold]What is dsoxlab?[/bold]

dsoxlab turns [bold]declarative exercises[/bold] into reproducible, runnable and
verifiable environments.

A [bold]catalog[/bold] is a repository that states what it offers: a root [cyan]meta.yml[/cyan]
for the topology, one [cyan]lab.yaml[/cyan] per lab for what that lab needs. Nothing
about a domain lives in the tool, so the same engine serves Linux, Ansible,
Terraform or Kubernetes labs, and any other catalog that honors the contract.

Labs are organised by [bold]section[/bold] and [bold]level[/bold], both named by the catalog itself.

Each lab declares:
  • an observable [bold]skill[/bold] to acquire,
  • a [bold]runtime[/bold] ([bold]shell[/bold] on your machine, or a [bold]vm[/bold] provisioned for you),
  • [bold]automated tests[/bold] that read the state of the system, not the commands typed,
  • [bold]hints[/bold] if you are stuck (with a score penalty),
  • a [bold]link[/bold] to the guide that goes with it.""",

    "fullhelp_workflow": """\
[bold]Typical workflow[/bold]

  1. [bold]dsoxlab list-labs[/bold]                   : browse available labs
  2. [bold]dsoxlab use linux/l1[/bold]                : focus on a section/level
  3. [bold]dsoxlab show <id>[/bold]                   : read objectives and details
  4. [bold]dsoxlab run <id>[/bold]                    : launch the lab environment
  5. Work inside the environment…
  6. [bold]dsoxlab hint <id>[/bold]                   : get a hint (costs points)
  7. [bold]dsoxlab check <id>[/bold]                  : run automated tests and get your score
  8. [bold]dsoxlab reset <id>[/bold]                  : reset to initial state and retry
  9. [bold]dsoxlab clean <id>[/bold]                  : destroy the environment when done""",

    "fullhelp_commands": """\
[bold]Command reference[/bold]

  [cyan]use <section>[/cyan][dim]/[/dim][cyan]<level>[/cyan]  Set the active context (filters list-labs and validate-structure).
                       Examples: [bold]linux[/bold]  [bold]linux/l1[/bold]  [bold]ansible/l2[/bold]
    [dim]--lang <code>[/dim]        Also sets the display language (en / fr).
    [dim]--reset / -r[/dim]         Clear the active context (show all labs again).

  [cyan]list-labs[/cyan]            List labs. Options:
    [dim]--section / -s[/dim]       Filter by section: the [dim]section[/dim] of each lab.yaml.
    [dim]--level   / -l[/dim]       Filter by level.
    [dim]--type    / -t[/dim]       Filter by type: [bold]lab[/bold], [bold]challenge[/bold] or [bold]capstone[/bold].
    [dim]--bloc    / -b[/dim]       Filter by bloc number.
    [dim]--all     / -a[/dim]       Ignore the active context. Filters add up with the
                       context; an empty result caused by it says so.
    [dim]--drafts[/dim]             Also list the labs declared [bold]status: draft[/bold],
                       marked as such. Hidden otherwise.
    [dim]--json[/dim]               The catalog as a machine document.

  [cyan]show <id>[/cyan]            Full details of a lab (skills, runtime, links …).
    [dim]--json[/dim]               The lab and its runtime status, as a document.

  [cyan]logs[/cyan]                   List or inspect local Ansible diagnostics.

  [cyan]config[/cyan]                 Manage local user preferences (show, get, set, reset).

  [cyan]tui[/cyan]                  Open the interactive catalogue, lab and account dashboard.

  [cyan]start[/cyan] [dim][<id>][/dim]         Play a lab end to end. Announces each step with the
                       single command that replays it alone: context, prerequisites,
                       infrastructure when the lab needs one, then the session.
                       It shortens the typing, never the understanding: a failure
                       names the step that broke and how to retry just that one.
    [dim]--target / -t[/dim]        Target for this run, as for [bold]run[/bold].
                       [dim]<id>[/dim] is optional: without it, the lab [bold]next[/bold] suggests.

  [cyan]run <id>[/cyan]             Start the lab environment (a shell, or a provisioned vm).
                       A draft lab runs too, named by its id, with a line
                       saying it is a draft. Same for check, submit and show.

  [cyan]resume[/cyan] [dim][<id>][/dim]       Go back to the last prepared lab without running its setup
                       again: reconnect only. It refuses, and says why, when the
                       working directory, the infrastructure or the provider changed.
    [dim]--immersive[/dim]          Reopen the Zellij workspace.

  [cyan]course[/cyan] [dim][<id>][/dim]        Display the whole course (README). Sections, from
                       course.yaml or the headings, only when asked for.
    [dim]--section / -s[/dim]       Section to display: number or id.
    [dim]--next    / -n[/dim]       Next section.  [dim]--prev / -p[/dim]: previous one.
    [dim]--drafts[/dim]             Show the course of a draft lab. Refused otherwise.
    [dim]--json[/dim]               The course as a document (Markdown, sections, position).
    [dim]--no-pager[/dim]           Print everything at once, without paging.
                       [dim]<id>[/dim] is optional if a lab is active in the session.

  [cyan]guide[/cyan] [dim][<id>][/dim]         Show the URL of the lab's online guide.
                       The course lives on the trainer's site, so the page renders
                       exactly as published. The address is [bold]printed[/bold], not
                       opened: it comes from the catalog, and where you go is
                       your call.
    [dim]--open[/dim]               Open it in a browser. Off by default.
    [dim]--print[/dim]              Print the URL. Kept for scripts: it is what the
                       command does by default.
                       [dim]<id>[/dim] is optional if a lab is active in the session.

  [cyan]challenge[/cyan] [dim][<id>][/dim]     Display the challenge mission (challenge/README.md).
    [dim]--json[/dim]               The brief as a document (Markdown).
    [dim]--no-pager[/dim]           Print everything at once, without paging.
                       [dim]<id>[/dim] is optional if a lab is active in the session.

  [cyan]hint[/cyan] [dim][<id>][/dim]          Display the next hint.
                       Each hint [yellow]lowers the maximum[/yellow] score you can reach.
                       [dim]<id>[/dim] is optional if a lab is active in the session.

  [cyan]check[/cyan] [dim][<id>][/dim]         Run tests, compute score, save to history.
                       Score = share of tests passed × (100 − cost of hints).
    [dim]--json[/dim]               The result as a document. Same exit code.
                       [dim]<id>[/dim] is optional if a lab is active in the session.

  [cyan]submit[/cyan] [dim][<id>][/dim]        Final submission: run tests, save score, then type [bold]exit[/bold] to end the session.
                       Use this when you are done with the lab.
                       On a lab declaring [bold]exam_passing_score[/bold], also renders a
                       [yellow]pass / fail verdict[/yellow] against that mark.
                       [dim]<id>[/dim] is optional if a lab is active in the session.

  [cyan]progress[/cyan]             Bloc-by-bloc progression summary (labs done, score, challenge, capstone).
                       Draft labs are not counted, here nor in next.
    [dim]--json[/dim]               The same progression, as a document.

  [cyan]next[/cyan]                 Recommend the next lab to complete in the active context.
    [dim]--json[/dim]               The suggestion and what remains, as a document.

  [cyan]scores[/cyan]               Show score history. A [bold]Verdict[/bold] column appears when the
                       catalog holds at least one lab with an exam pass mark.
    [dim]--section / -s[/dim]       Filter by section.
    [dim]--lab     / -l[/dim]       Filter by lab.
    [dim]--top     / -n[/dim]       Limit number of results.
    [dim]--json[/dim]               The history and each exam verdict, as a document.
    [dim]--ui[/dim]                 With --lab: the filtered view an interface reads (JSON).

  [cyan]export[/cyan]               Every result as a JSON document, for reading elsewhere.
                       Unlike [bold]scores[/bold], which is a display, it is never
                       truncated, and each line carries the catalog, the lab type
                       and an explicit [bold]validated[/bold] verdict.
    [dim]--lab <id>[/dim]           Only that lab's last attempt, same document,
                       [bold]count: 1[/bold]. What a portal or a trainer expects.
    [dim]--out <file>[/dim]         Write it to a file; standard output stays empty.
                       Never overwrites without [bold]--force[/bold].

  [cyan]login[/cyan]                Sign in to the portal this catalog declares. Nothing
                       is ever sent without it, and nothing is sent by it either.
    [dim]--no-browser[/dim]         No browser here: print the URL to open elsewhere,
                       then paste back the URL you land on.

  [cyan]push[/cyan]                 Send your recorded attempts to your account. Merged,
                       never overwritten: the account may hold attempts played on
                       another machine, and they are kept.
    [dim]--dry-run[/dim]            Say what would be sent and stop there.
                       Attempts on a draft lab are never sent, nor exported.
    [dim]--history[/dim]            Show the last sends, kept on this machine.

  [cyan]logout[/cyan]               Forget the local session for this portal.
  [cyan]reset <id>[/cyan]           Clean + restart the lab from scratch
                       (with confirmation: work in progress is lost).
    [dim]--yes / -y[/dim]           Skip confirmation.

  [cyan]clean <id>[/cyan]           Destroy environment resources (with confirmation).
    [dim]--yes / -y[/dim]           Skip confirmation.

  [cyan]validate-structure[/cyan]   Check all lab.yaml files and directory layout.
    [dim]--json[/dim]               Every issue with its rule key, as a document.
                       Same exit code: 1 as soon as one lab fails.

  [cyan]doctor[/cyan]               Diagnose the environment: every missing step at once,
                       numbered in the order to do them, each command on its
                       own line, ready to paste. A component this repo does not
                       need stays optional and never shows up as an error.
    [dim]--fix[/dim]                Show the plan, then run it once confirmed: steps
                       without sudo by dsoxlab, sudo steps through the
                       workstation playbook shipped with dsoxlab, run once,
                       asking for your password once.
                       Each step is checked again; the first failure stops.
    [dim]--yes[/dim]                Run the plan without asking (needed without a terminal).
    [dim]--clients[/dim]            With --fix, also install the optional Docker, Incus and Zellij.
    [dim]--zellij[/dim]             With --fix, install Zellij alone, for dsoxlab tui: no sudo,
                       nothing else installed.
    [dim]--all[/dim]                With --fix, install every supported component: KVM,
                       Docker, Incus, Terraform, Ansible and its collections.
    [dim]-v[/dim]                   Every check, and the warnings on green lines.
    [dim]--json[/dim]               The diagnosis as a document, each check carrying a
                       stable key and state. Not with [bold]--fix[/bold].
    [dim]--strict[/dim]             Turn the diagnosis into an exit code, for a script:
                       [bold]9[/bold] if a required check fails, [bold]10[/bold] if it could not
                       be measured. Without it, doctor always exits 0.

  [cyan]demo[/cyan]                 Install a demonstration catalog and a first lab you can
                       play right away, with nothing to clone or provision.
    [dim]--force[/dim]              Reinstall over it (loses progress).

  [cyan]new catalog <id>[/cyan]     Scaffolds an empty but compliant catalog: meta.yml,
                       labs/, ssh/, conftest.py, CI and release workflows,
                       pre-commit, governance files and its own tests. It passes
                       [cyan]validate-structure[/cyan] with no edit.
    [dim]--in <dir>[/dim]           Where to create it. Defaults to the current directory.
    [dim]--github <owner>[/dim]     GitHub owner of the repository <owner>/<id>, written
                       in the five README badges (CI, Scorecard, Plumber,
                       SLSA 3, licence) and the RELEASING commands. Without
                       it, they read [bold]<owner>[/bold], to replace.
  [cyan]new lab <id>[/cyan]         Scaffolds a compliant lab, discovered by the next
                       [cyan]list-labs[/cyan]. Its test [bold]fails[/bold] until it is written: a
                       skeleton green from the start would teach grading
                       without checking anything.
    [dim]--runtime <type>[/dim]     [bold]shell[/bold] (local workshop) or [bold]vm[/bold] (dedicated machine).

  [cyan]catalog list[/cyan]         Known catalogues, and the ones installed.
    [dim]--drafts[/dim]             Also list the catalogues the manifest marks draft.
                       Hidden otherwise; catalog add <url> still installs them.
    [dim]--json[/dim]               Machine document instead of tables.
  [cyan]catalog add <id|url>[/cyan] Installs a catalogue and makes it active. The id comes
                       from the packaged manifest; any git URL is accepted too,
                       the manifest restricts nothing.
    [dim]--force[/dim]              Reinstall over it (loses progress).
  [cyan]catalog use <id>[/cyan]     Chooses the active catalogue, the one used without
                       having to sit in its directory.
  [cyan]catalog update [id][/cyan]  Updates one installed catalogue, or all of them.
  [cyan]catalog remove <id>[/cyan]  Removes an installed catalogue.

  [cyan]provision[/cyan]            Bring up the infrastructure for vm labs (terraform apply).
                       Refuses to start when machines left by a failed
                       provisioning are still defined on the hypervisor, and
                       names the command that removes them.
    [dim]--host <fqdn>[/dim]         Target a single machine. Repeatable.
    [dim]--bootstrap[/dim]           Replay the catalog's foundation ([dim]infra.bootstrap[/dim])
                       even if it is already in place.
    [dim]--prune[/dim]               Destroy the machines the state holds but this meta.yml
                       does not declare. Without it, provision refuses (exit 12)
                       and names them: another checkout probably uses them.

  [cyan]status [lab][/cyan]         Where the active lab stands, or the one you name:
                       [bold]not started[/bold], [bold]ready[/bold], [bold]in progress[/bold], [bold]attempted[/bold],
                       [bold]validated[/bold], or
                       [bold]degraded[/bold] when a declared service no longer runs. Ready
                       and in progress differ by the contents of the working
                       directory, compared with what [cyan]run[/cyan] had put there.
                       Validated means an attempt passed every check, or the
                       pass mark of an exam; attempted, a score without that.
    [dim]--json[/dim]               The state under a stable key, readable without translating.

  [cyan]infra status[/cyan]         Check SSH connectivity of the declared hosts, and say why
                       one stays silent. On a provider whose machine state can
                       be queried, the hypervisor is [bold]asked[/bold]: a domain that
                       does not exist, one that is stopped and one that is
                       booting call for three different gestures.
                       [dim]Was named « status » until 0.1.67.[/dim]
    [dim]--json[/dim]               Host reachability, as a document.

  [cyan]infra resources[/cyan]      The machines and containers dsoxlab runs on this computer,
                       all catalogs together: state (running, paused, stopped),
                       memory allocated and used, and the computer's memory.
                       Read-only, and it needs no catalog. A source that does not
                       answer shows as "not measured", never as empty.
    [dim]--json[/dim]               The same, as a document.

  [cyan]infra origin <res>[/cyan]   Where a provisioned resource comes from: which catalog, and
                       the directory it was provisioned from. Read-only, and it
                       needs no catalog: it answers from anywhere, which is the
                       whole point in front of a `virsh list --all`. The path is
                       the one recorded AT provisioning time and is never
                       rewritten; its current state is shown next to it.
    [dim]--all[/dim]                Everything recorded on this machine, all catalogs.
    [dim]--provider[/dim]           Narrow to kvm or incus, when a name is held by both.
    [dim]--json[/dim]               The same, as a document.

  [cyan]infra stop[/cyan]           Shuts the catalogue's machines down cleanly, without
                       destroying them: disks kept, memory freed. Only the
                       hosts this meta.yml declares are touched (kvm, incus).
    [dim]--host <name>[/dim]         This machine (FQDN or short name). Repeatable.
    [dim]--all[/dim]                Every machine of the catalogue. One of the two is required.
    [dim]--timeout <s>[/dim]         Time allowed for the clean shutdown (120 s).
    [dim]--force[/dim]              Cuts the power of a machine still running after
                       the timeout. Deletes nothing.
  [cyan]infra pause[/cyan]          Freezes the machines: the CPU is freed, [bold]not[/bold] the memory.
  [cyan]infra start[/cyan]          Starts stopped machines again and resumes frozen ones.
                       infra status then tells when they answer over SSH.
                       pause and start also take --host or --all.

  [cyan]ssh <host>[/cyan]           Open an interactive session on a lab host.

  [cyan]vm create <name>[/cyan]     A VM in one command, without a meta.yml: dsoxlab writes
                       the one-host stack itself, picks a free subnet, creates
                       the key, then provisions. Returns once the VM answers
                       over SSH.
    [dim]--distro[/dim]             ubuntu24 by default; alma10, debian13, ubuntu26…
    [dim]--ram --cpu --disk[/dim]   Size: 2048 MB, 2 vCPU, 20 GB by default.
    [dim]--extra-disk[/dim]         A second empty disk (/dev/vdb), in GB.
    [dim]--provider[/dim]           kvm or incus; kvm if available, else incus.
  [cyan]vm ssh <name>[/cyan]        Open a session on the VM.
  [cyan]vm list[/cyan]              The VMs created this way, with their size and address.
  [cyan]vm destroy <name>[/cyan]    Destroy the VM, then remove its files: nothing is left.

  [cyan]destroy[/cyan]              Tear down the infrastructure for vm labs (terraform destroy),
                       then remove, after confirmation, the machines a failed
                       provisioning left defined outside the Terraform state.
                       Exits non-zero if any of them remains.
    [dim]--yes[/dim]                 Do not ask for confirmation, orphan machines included.
    [dim]--optional-hosts[/dim]      Remove only the optional hosts labs have started;
                       the common hosts stay up. `clean` never removes them.

  [cyan]completion install[/cyan]   Install shell auto-completion (bash, zsh).
                       Reload your shell afterwards: [bold]exec $SHELL[/bold]
  [cyan]completion show[/cyan]      Print the script on stdout, writing nothing.
    [dim]--shell <name>[/dim]      zsh, bash or fish. Default: the current shell.

  [cyan]install[/cyan]              [bold]Deprecated[/bold] since 0.1.62, removed in 0.3.0.
                       Does what [bold]completion install[/bold] does, and warns.

  [cyan]support[/cyan]              Diagnostic report to paste into an issue:
                       versions, tools, catalog, latest traces. Anonymised by
                       default (no personal path, no public address).
    [dim]--json[/dim]               The same content, as a machine document.
    [dim]--log-lines <n>[/dim]      How many log lines to include (0 for none).
    [dim]--issue[/dim]              Open a prefilled issue in the repository that
                         should receive it: the lab catalogue whenever you are
                         inside one, the engine otherwise.
    [dim]--engine[/dim]             Force the engine repository.
    [dim]--catalog[/dim]            Force the lab catalogue.
    [dim]--print[/dim]              Print the URL instead of opening a browser.
    [dim]--yes[/dim] [dim]/[/dim] [dim]-y[/dim]           Open without asking for confirmation.

  [cyan]fullhelp[/cyan]             This guide.

[bold]Global options[/bold] [dim](before the command)[/dim]

  [dim]--verbose / -v[/dim]       Say what the engine is doing, on standard error.
                       Repeatable: [bold]-v[/bold] for information,
                       [bold]-vv[/bold] for full detail.
  [dim]--debug[/dim]              Same as [bold]-vv[/bold].
  [dim]--version[/dim]            Print the version and exit.

  The full log is written to [bold]~/.local/state/dsoxlab/dsoxlab.log[/bold]
  either way, so there is no need to replay the command. It never goes to
  standard output: [bold]--json[/bold] stays machine-readable, even in verbose
  mode.""",

    "fullhelp_machine": """\
[bold]Machine output[/bold]

  [bold]--json[/bold] turns a command into one document meant for a program: an editor
  extension, a dashboard, a tracking script. Ten commands take it: [bold]list-labs[/bold],
  [bold]show[/bold], [bold]progress[/bold], [bold]next[/bold], [bold]scores[/bold], [bold]check[/bold], [bold]status[/bold], [bold]doctor[/bold],
  [bold]validate-structure[/bold] and [bold]support[/bold].

  Standard output then carries the document and [bold]nothing else[/bold]. Notices,
  tips and the update warning all go to standard error, so a pipe reads clean.

  Every document carries a [bold]schema[/bold] number. Adding a field keeps that number;
  changing what a field means increments it.

  A verdict is read from a stable [bold]key[/bold] and a [bold]state[/bold] token, never from the
  translated label beside them: no integration should have to parse English or
  French to know whether something is green or red.

  [bold]--json[/bold] changes the shape of the output, never the verdict nor the exit
  code. On a hard error (unknown lab, unreadable meta.yml) standard output stays
  empty, the reason goes to standard error, and the code is unchanged.

  Field by field: [bold]docs/machine-output.md[/bold].""",

    "fullhelp_runtimes": """\
[bold]Runtimes[/bold]

  [bold]shell[/bold]   Simple exercises in the current shell, no VM required.
  [bold]vm[/bold]      Full machine, required for persistence, services, storage.
          Which backend serves it (KVM/libvirt, Incus, Outscale) is declared by
          the catalog in [bold]meta.yml: infra.provider[/bold], not by the lab.

Use [bold]dsoxlab doctor[/bold] to check what is available on your machine.""",

    "fullhelp_language": """\
[bold]Language[/bold]

Lab titles and descriptions can be displayed in different languages.

  [bold]Priority:[/bold] DSOXLAB_LANG env var  >  context file  >  system LANG  >  en

  Set permanently:   [bold]dsoxlab use linux --lang fr[/bold]
  Set for one call:  [bold]DSOXLAB_LANG=fr dsoxlab list-labs[/bold]""",

    "fullhelp_update": """\
[bold]Updates[/bold]

dsoxlab checks once a day whether a newer version exists on PyPI, and says so
at the end of a command. The check never blocks anything: offline, it stays
silent.

  Upgrade:  [bold]uv tool upgrade dsoxlab[/bold]
  Disable:  [bold]DSOXLAB_NO_UPDATE_CHECK=1[/bold]""",

    "fullhelp_scoring": """\
[bold]Scoring[/bold]

  Score starts at [green]100 pts[/green].
  Each hint used costs points (defined per lab in [dim]hints.yaml[/dim]).
  [bold]dsoxlab check[/bold] calculates the final score and saves it.
  [bold]dsoxlab scores[/bold] shows your history.
  [bold]dsoxlab export[/bold] writes every result as a JSON document, with no
  limit and an explicit verdict per lab, for reading it elsewhere.""",

    # ── install ───────────────────────────────────────────────────────────────────
    "install_wrapper":              "Wrapper installed: {path}  →  {source}",
    "install_wrapper_deja":
        "A launcher already points at this binary ({path}): it most likely comes from `uv tool install` or pipx. Leaving it alone, since overwriting it would only undo what their next upgrade restores.",
    "install_completion":           "Completion script: {path}",
    "install_rc":                   "Shell config updated: {path}. Reload with: exec $SHELL",
    "install_completion_unsupported": "Auto-completion not supported for shell: {shell} (bash and zsh only).",
    "install_reload":               "Reload your shell to activate changes: [bold]exec $SHELL[/bold]",

    # ── use ───────────────────────────────────────────────────────────────────
    "context_set":      "Active context: [bold]{label}[/bold]",
    "context_set_info": "Commands list-labs and validate-structure now use this filter by default.",
    "context_lang_set": "Language set to [bold]{lang}[/bold]. Lab titles and descriptions will be shown in this language.",
    "context_target_set": "Default target set to [bold]{target}[/bold]. 'dsoxlab run' will use it unless --target is given.",
    "context_provider_set": "Active provider: [bold]{provider}[/bold]",
    "meta_read_failed": "Cannot read meta.yml: {error}",
    "context_cleared":  "Context reset: all labs are now visible.",
    "context_active":   "Active context: [bold]{label}[/bold]. Use [bold]dsoxlab use --reset[/bold] to see all.",

    # ── show ──────────────────────────────────────────────────────────────────
    "runtime_unavailable": "runtime unavailable",

    # ── run ───────────────────────────────────────────────────────────────────
    "services_docker_absent": "This lab needs a containerised service, but Docker is not reachable. Start Docker, then run the command again.",
    "service_pulling": "Pulling image {image}… (first time, this may take a while)",
    "service_pull_echec": "pulling image {image} failed: {detail}",
    "service_starting":   "Starting service [bold]{name}[/bold] ({image})…",
    "service_ready":      "Service [bold]{name}[/bold] is ready.",
    "service_failed":     "Service [bold]{name}[/bold] could not start: {detail}",
    "service_stopped":    "Service [bold]{name}[/bold] stopped.",
    "lab_starting":       "Starting lab [bold]{lab_id}[/bold] (runtime: {runtime})…",
    "lab_ready":          "Lab {lab_id} ready. You are now in [bold]{workdir}/[/bold], your isolated working directory.",
    "lab_ready_local":    "Lab {lab_id} ready. You are on [bold]your own machine[/bold], at the repository root.",
    "lab_ready_target":   "Lab {lab_id} ready. You are connected to [bold]{host}[/bold].",
    "lab_subshell_tip":   "Type [bold]dsoxlab check[/bold] to validate your work, or [bold]exit[/bold] to leave the session.",
    "lab_welcome_title":  "How this lab works",
    "lab_welcome_course": "The guided exercises of the course.",
    "lab_welcome_challenge": "The mission: what you have to produce.",
    "lab_welcome_check":  "Run the tests. [bold]The score is saved.[/bold]",
    "lab_welcome_submit": "Final submission: [bold]saves[/bold], then leaves.",
    "lab_welcome_hint":   "Reveal the next hint, [red]at the cost of points[/red].",
    "lab_welcome_session_local": "You are on [bold]your own machine[/bold], at the repository root: this is where you write your code and run your commands against the lab hosts.",
    "lab_welcome_exit":   "[bold]exit[/bold] leaves the session at any time, saving nothing.",
    "lab_welcome_session_target": "You are about to be connected to [bold]{host}[/bold]: work there as on a real machine.",
    "lab_welcome_commands_here": "dsoxlab does not exist there: the commands below run from [bold]your own machine[/bold], after [bold]exit[/bold] or in a second terminal.",
    "lab_welcome_labdir":  "The lab lives in [bold]{labdir}/[/bold]: the paths in the mission are relative to that directory.",
    "lab_welcome_local_ssh": "The lab machine is [bold]{host}[/bold]: connect with [bold]dsoxlab ssh {host}[/bold] when the brief asks for it (a plain ssh would fail: the name does not resolve and the key belongs to the repository).",
    "lab_welcome_start_here": "Start with [bold]dsoxlab challenge[/bold]: the mission states which files to create and what will be checked.",
    "lab_session_ended":  "Session ended for [bold]{lab_id}[/bold]. Back to your original directory.",
    "lab_session_ended_local": "Session ended for [bold]{lab_id}[/bold]. Your work is kept: run [bold]dsoxlab check[/bold] again whenever you want.",
    "no_active_lab":      "No active lab in session. Run [bold]dsoxlab run <id>[/bold] first, or pass the lab identifier explicitly.",
    "course_missing":      "No course for this lab: README.md is missing.",
    "course_tip":          "Challenge ready: dsoxlab challenge {id}",
    "course_list_title":   "Available courses",
    "course_list_col_id":  "Lab ID",
    "course_list_col_title": "Title",
    "course_list_col_status": "Course",
    "challenge_missing":   "This lab has no brief: challenge/README.md is missing.",
    "challenge_workdir":   "Working directory: {path}",

    # ── hint ──────────────────────────────────────────────────────────────────
    "check_validation_sans_note":
        "This lab defends a published guide: its tests measure facts, not you. "
        "Nothing is recorded, and no score is given: a red test means the "
        "guide needs refreshing.",
    "hint_sans_objet":
        "No hint here: this lab defends a published guide rather than teaching "
        "you something. There is nothing to find, and nothing to deduct.",
    "no_hints":       "No hints available for this lab.",
    "all_hints_used": "All hints used ({count}/{total}).",

    # ── check ─────────────────────────────────────────────────────────────────
    "validating":         "Validating [bold]{lab_id}[/bold]…",
    "check_result_saved": "Result saved to history ({score}/{max_score} pts).",
    "check_tout_skippe":
        "None of the {total} collected tests ran: they all skipped, so nothing "
        "was measured. This is neither a pass nor a failure, and no score was "
        "recorded.",
    "check_tout_skippe_suite":
        "A test skips when its lab is not ready: the working directory has not "
        "been prepared, or a service it needs is down. Start it first: "
        "dsoxlab run {lab_id}",
    "all_tests_passed":    "All tests passed.",
    "tests_failed":        "Some tests failed.",
    "check_tip_submit":    "Score saved. Run [bold]dsoxlab submit[/bold] to record your final attempt and end the session.",
    "submit_success":      "Submission recorded: [green]{score}/{max_score} pts[/green]. All tests passed.",
    "submit_partial":      "Submission recorded: [yellow]{score}/{max_score} pts[/yellow] ({passed}/{total} tests passed). Fix and re-submit if needed.",
    "submit_sans_mesure":
        "No test could run, so nothing was recorded: an absence of measurement "
        "is not a score of zero. Read the output above, then submit again.",
    "submit_exit_cta":     "[bold green]\u2714 Attempt saved.[/bold green] Type [bold]exit[/bold] to return to your original directory.",
    "submit_done":         "[bold green]\u2714 Attempt saved.[/bold green] Continue with [bold]dsoxlab run <lab>[/bold] or release the infra with [bold]dsoxlab destroy[/bold].",
    # No green tick, and no invitation to move on: the test is refused, and the
    # expected move is to fix the requirement, not to start the next lab.
    "tui_reprise": "Resuming the learning workspace that is already open.",
    "tui_session_remplacee": "The previous learning workspace session had ended: opening a new one.",
    "submit_done_sans_machine": "[bold green]\u2714 Attempt saved.[/bold green] Continue with [bold]dsoxlab run <lab>[/bold].",
    "submit_done_refus":   "Attempt recorded. Fix the requirement above, then [bold]dsoxlab submit[/bold] again.",

    # ── reset ─────────────────────────────────────────────────────────────────
    "resetting": "Resetting [bold]{lab_id}[/bold]…",
    "lab_reset": "Lab reset.",
    # Outside a terminal, `typer.confirm` answered "Aborted": two words with no
    # subject and no next move, while `--yes` is the answer.
    "confirmation_sans_terminal":
        "This command asks for a confirmation, and there is no terminal to give "
        "it. Run it again with [bold]--yes[/bold] to confirm without being "
        "asked.",

    # ── clean ─────────────────────────────────────────────────────────────────
    "confirm_clean": "Delete resources for lab {lab_id}?",
    "confirm_reset": "Reset lab {lab_id}? Your work in progress is lost.",
    "cleaning":      "Cleaning [bold]{lab_id}[/bold]…",
    "check_lab_nettoye":
        "{lab_id} has been cleaned: dsoxlab clean put the machine back in the "
        "state the other labs need, so there is no work left to grade. Start "
        "the lab again first: dsoxlab run {lab_id}",
    "clean_done":    "Clean complete.",

    # ── validate-structure ────────────────────────────────────────────────────
    "all_labs_valid":         "All labs are valid.",
    "labs_have_issues":       "Some labs have structure or metadata issues.",
    "labs_have_issues_count": "{count} lab(s) out of {total} have structure or metadata issues.",
    "opt_check_urls":
        "Also check that every doc_url answers (hits the network).",
    "structure_issues_header": "\n[bold]Lab structure:[/bold]",
    "content_issues_header":
        "\n[bold]Content:[/bold]",
    # Deux titres, parce que ce sont deux verdicts : le site a répondu et sa
    # réponse est mauvaise (défaut du lab), ou il n'a pas répondu du tout
    # (incident de réseau, qui ne fait pas échouer).
    "doc_url_issues_header":
        "\n[bold red]Guides answering with an error:[/bold red]",
    "doc_url_unreachable_ligne": "{lab}: {url} ({raison})",
    "doc_url_unreachable_header":
        "\n[bold yellow]Guides that could not be checked normally:[/bold yellow]",
    "doc_url_unreachable_note":
        "Not counted as a failure: the network did not answer, the site's "
        "protection or rate limit stopped the request, or the run limit was "
        "reached. None of this says the lab is wrong. A page that answers 404 "
        "is listed above instead, and does fail the check.",
    "checking_doc_urls":
        "Checking doc_url for {count} lab(s)…",
    "metadata_issues_header": "\n[bold red]Metadata issues:[/bold red]",

    # ── validate-structure: what each validator found ────────────────────────
    # Les validators ne composent aucune phrase : ils portent une clé et ses
    # paramètres, et le texte se dit ici, dans la langue de l'auteur.
    "struct_missing_file": "Missing file: {name}",
    "struct_missing_dir":  "Missing directory: {name}/",
    "struct_vm_targets_empty":
        "runtime.type is 'vm' but runtime.targets[] is empty. Declare at least "
        "one target, with its name and its host.",
    "struct_default_unknown":
        "runtime.default='{default}' matches no runtime.targets[].name. "
        "Available: {available}",
    "struct_session_unknown":
        "runtime.session='{session}' is unknown. Accepted values: 'target' (SSH "
        "session on targets[].host, the default) or 'local' (sub-shell on the "
        "learner's machine, for a lab driven from the repository).",
    "struct_shell_workdir_empty":
        "runtime.type is 'shell' but runtime.workdir is empty. Declare the work "
        "directory (e.g. workdir: challenge/work).",
    "struct_forbidden_cleanup_sh_vm":
        "cleanup.sh is not allowed for runtime: vm. Use cleanup.yaml.",
    "struct_forbidden_cleanup_sh_shell":
        "cleanup.sh is not allowed for runtime: shell. Declare fixtures in lab.yaml.",
    "struct_forbidden_kvm_sh":
        "runtime/kvm.sh is not allowed. Use setup.yaml.",
    "struct_forbidden_incus_sh":
        "runtime/incus.sh is not allowed. Use setup.yaml.",
    "struct_forbidden_shell_sh":
        "runtime/shell.sh is not allowed. Preparation is declared through "
        "runtime.workdir and runtime.fixtures.",
    "struct_forbidden_scenario":
        "scenario.md is no longer part of a lab: the situation and the mission "
        "both go in challenge/README.md (and README.fr.md).",
    "struct_forbidden_makefile":
        "A Makefile is not allowed in a lab: dsoxlab drives everything.",

    "metadata_field_empty": "the '{field}' field is empty",
    "metadata_list_empty":  "the '{field}' list is empty",
    "metadata_doc_url_scheme": "invalid URL (http/https scheme expected): {url}",
    "metadata_lab_type_invalid":
        "Invalid value '{value}'. Expected one of: {expected}",
    "metadata_lecons_vide": (
        "The criterion `{criterion}` declares an empty lessons list: leave the "
        "key out, or give it one to five URLs."
    ),
    "metadata_lecons_trop": (
        "The criterion `{criterion}` lists {count} lessons; at most {max} are accepted."
    ),
    "metadata_lecon_url_invalide": (
        "The criterion `{criterion}` lists the lesson `{value}`, which is not an "
        "http(s) URL."
    ),
    "metadata_lecon_doublon": (
        "The criterion `{criterion}` lists the lesson `{value}` twice."
    ),
    "metadata_feedback_inconnu": (
        "feedback is `{value}`; expected one of: {expected}. The engine "
        "applies the default of the lab type instead."
    ),
    "metadata_feedback_lab_guide": (
        "feedback is `{value}` on a guided lab: a lab teaches, so it shows "
        "the whole message of a failed check. Declare `feedback: full`, or "
        "remove the key."
    ),
    "metadata_feedback_epreuve_ouverte": (
        "feedback is `full` on a {lab_type}: a {lab_type} assesses, and the "
        "whole message would give the answer away. Declare `first-line` or "
        "`verdict`, or remove the key."
    ),
    "metadata_critere_id_invalide": (
        "criteria declares the id `{value}`, which does not match "
        "[\\w.:\\[\\]-]{{1,128}}: letters, digits and _ . : [ ] -, 128 "
        "characters at most."
    ),
    "metadata_critere_id_double": (
        "criteria declares the id `{value}` twice: an identifier names one criterion."
    ),
    "metadata_critere_sans_test": (
        "The criterion `{value}` lists no test: it would never be evaluated."
    ),
    "metadata_critere_test_inconnu": (
        "The criterion `{criterion}` names `{value}`, and no test function of "
        "that name exists in challenge/tests/. A renamed test would silently "
        "empty the criterion."
    ),
    "metadata_critere_test_partage": (
        "The test `{value}` belongs to several criteria ({criteria}): a test "
        "proves at most one criterion."
    ),
    "metadata_blocking_check_inconnu": (
        "exam_blocking_checks names `{value}`, and no test of that name "
        "exists in challenge/tests/test_functional.py. A renamed test "
        "would disarm the requirement in silence."
    ),
    "metadata_blocking_sans_epreuve": (
        "exam_blocking_checks is declared on a `{value}` lab, which grades "
        "nobody. Only {expected} evaluate."
    ),
    "metadata_exam_score_invalid":
        "Invalid value '{value}'. Expected a percentage of the lab scale, "
        "between 1 and 100 (omit the field for a lab that is not an exam).",
    "metadata_exam_score_sans_epreuve":
        "A {score}% passing score on lab_type '{value}', which does not "
        "assess. The forms that assess are: {expected}. Declare the lab as "
        "one of them, or drop exam_passing_score.",

    "content_broken_links": "{count} dead relative link(s): {links}",
    "content_solution_unreadable": "unreadable: {error}",
    "content_solution_plaintext":
        "solution in plain text: encrypt it with 'ansible-vault encrypt', "
        "otherwise git keeps it forever and the lab is spoiled",
    "content_scoring_tasks_vs_tests":
        "{tasks} scored task(s) for {tests} test(s): the score is computed per "
        "test, so the scale on display is not the mark that comes out",
    "content_scoring_points_mismatch":
        "the tasks add up to {total} points, the header announces {announced}",
    "content_scoring_count_mismatch":
        "{count} scored task(s), the header announces {announced}",
    "content_missing_english": "no English counterpart ({name})",
    "content_target_host_unknown":
        "target '{target}' aims at host '{host}', missing from infra.hosts in meta.yml",
    # ── security: what a catalog may not make the engine do ─────────────────
    "portail_refuse":
        "learning.portal_url cannot be used: {reason}. A learning portal is "
        "declared in https, because the link carries a learner's results",
    "securite_url_vide": "an empty URL",
    "securite_url_caractere":
        "a control character ({code}), which has no place in a URL",
    "securite_url_illisible": "a URL this tool cannot parse",
    "securite_url_schema":
        "scheme '{scheme}', outside the accepted schemes ({allowed})",
    "securite_url_sans_hote": "no host",
    "securite_url_identifiants":
        "credentials before the host: the eye reads the first name, the "
        "browser goes to the second",
    "cmd_guide_opt_open":
        "Open the URL in a browser. Off by default: the address comes from the "
        "catalog, and you decide where to go",
    "url_refusee_inline": "rejected ({reason})",
    "url_refusee":
        "{field} was refused: {reason}",
    "url_refusee_suite":
        "This value comes from the catalog, which dsoxlab treats as untrusted "
        "input. It is displayed and used nowhere until it is corrected.",

    "content_prerequisite_unknown":
        "prerequisite '{prerequisite}' names no lab of this catalog",
    "content_prerequisite_self":
        "prerequisite '{lab}' is the lab itself",
    "content_transfer_invalid_id":
        "transfer_of '{value}' is not a lab identifier (letters, digits, '.', '_' "
        "and '-', starting with a letter or a digit)",
    "content_transfer_unknown":
        "transfer_of '{target}' names no lab of this catalog",
    "content_transfer_self":
        "transfer_of '{lab}' is the lab itself",
    "content_transfer_chain":
        "transfer_of '{target}' is itself a transfer variant of '{origin}': "
        "point to the original lab, a family is one original lab and its variants",
    "content_transfer_validation":
        "transfer_of links '{lab}', whose lab_type is validation: a validation "
        "lab measures nobody, so it takes no part in a transfer family",
    "content_role_host_unknown":
        "role '{role}' aims at '{host}', missing from infra.hosts in meta.yml",
    # ── fixtures: the directory and the declaration must agree ──────────────
    "content_fixture_missing":
        "fixture declared but missing from fixtures/: '{fixture}' will never "
        "be copied",
    "content_fixture_undeclared":
        "'{fixture}' sits in fixtures/ but is not declared in runtime.fixtures: "
        "it will not be copied, and the work directory will stay empty",
    "content_fixture_escapes":
        "'{fixture}' escapes the workdir: a fixture path is relative to "
        "fixtures/, with no '..' and no absolute path",

    "content_doc_url_no_scheme": "no URL scheme",
    "content_doc_url_scheme": "unexpected scheme: {scheme}",
    "content_doc_url_unreachable": "unreachable: {error}",
    "content_doc_url_status": "HTTP {code}",
    "content_doc_url_blocked": "blocked by the site's protection (HTTP {code}), not a broken link",
    "content_doc_url_rate_limited": "rate-limited by the site (HTTP {code}) after three attempts",
    "content_doc_url_head_refused": "the site refuses HEAD (HTTP 405); the page answered in GET",
    "content_doc_url_not_checked": "not checked: the limit of {max} URLs per run was reached",

    # ── contract fields the engine cannot read (models/) ─────────────────────
    # Levées par la lecture d'un meta.yml, qui s'affiche. La CLI encadre ces
    # phrases du chemin du fichier ; elles n'ont donc pas à le porter.
    "contract_field_not_int":
        "'{field}' must be an integer (got: {got}).",
    "contract_field_not_list":
        "'{field}' must be a list (got: {got}).",
    "contract_field_not_mapping":
        "'{field}' must be a mapping (got: {got}).",
    "contract_field_not_mapping_list":
        "'{field}' must be a list of mappings (got: {got}).",
    "contract_root_not_mapping":
        "the document must be a YAML mapping (got: {got}).",
    "contract_repo_required":
        "'repo.id' is required (dsoxlab contract).",
    "detail_labs_infra_seule":
        "no lab in {root}: this repository only provisions infrastructure.",
    "category_absente_avec_labs":
        "this repository carries {labs} lab(s) but declares no 'repo.category'. "
        "Every lab that does not set its own 'section' inherits an empty one, "
        "and stays out of reach of 'list-labs --section'.",
    "contract_provider_empty_list":
        "'infra.provider' is an empty list. Declare at least one provider "
        "(e.g. 'kvm').",
    "contract_provider_bad_type":
        "'infra.provider' must be a string or a list of strings, not {got}.",
    "contract_provider_not_declared":
        "DSOXLAB_PROVIDER='{provider}' is not among the providers this meta.yml "
        "declares: {candidates}",

    # ── contract version (schema_version) ─────────────────────────────────────
    "contract_issues_header": "\n[bold red]Contract version:[/bold red]",
    "repo_fields_header": "\n[bold red]The meta.yml of this repository:[/bold red]",
    "schema_version_invalid":
        "'schema_version' must be a YAML integer of at least 1, and no greater "
        "than {supported}, the latest contract this dsoxlab reads (got: {got}). "
        "Leave the field out and the file is read as version 1.",
    "schema_version_too_new":
        "declares schema_version {found}, beyond version {supported}, which is "
        "the latest contract this dsoxlab reads. Upgrade the tool: "
        "uv tool upgrade dsoxlab",
    "schema_version_meta_too_new":
        "This catalog requires a newer dsoxlab. {path} declares contract "
        "schema_version {found}, and this dsoxlab only reads the contract up to "
        "version {supported}. Upgrade the tool: uv tool upgrade dsoxlab",
    "schema_version_lab_skipped":
        "Lab left out: {path} declares contract schema_version {found}, beyond "
        "version {supported}, which is the latest this dsoxlab reads. The rest "
        "of the catalog is listed as usual. Upgrade the tool to get this lab: "
        "uv tool upgrade dsoxlab",

    # ── doctor — component labels ─────────────────────────────────────────────
    "check_python":   "Python",
    "check_pytest":   "pytest",
    "check_shell":    "ShellRuntime",
    "check_incus":    "incus",
    "check_kvm":      "virsh/KVM",
    "check_provider": "Infra provider",
    "check_terraform":    "Terraform",
    "check_tf_providers": "Terraform providers",
    "check_ansible":      "ansible-playbook",
    "check_collections":  "Ansible collections",
    "etape_git": 'Install git',
    "etape_provider": 'Choose the provider for the machines',
    "etape_kvm": 'Install libvirt and QEMU',
    "etape_libvirtd": 'Start libvirt, now and at every boot',
    "etape_groupes": "Give your account access to the hypervisor, then log in again",
    "etape_libvirt_pool": 'Create the libvirt disk pool',
    "etape_efi": 'Install the EFI firmware for the machines',
    "etape_terraform": "Install Terraform, from HashiCorp's official repository",
    "etape_ansible": 'Install Ansible',
    "etape_collections": "Install the catalogue's Ansible collections",
    "etape_cle_ssh": "Create the catalogue's SSH key",
    "etape_ssh_include": "Make ssh read dsoxlab's fragments",
    "etape_incus": 'Install Incus',
    "etape_docker": "Install Docker, from Docker's official repository",
    "etape_labs": 'Get a catalogue',
    "etape_reparer": 'Fix: {label}',
    "doctor_entete_catalogue": 'catalogue {id}',
    "doctor_entete_labs": '{count} labs',
    "doctor_entete_labs_1": '1 lab',
    "doctor_entete_sans_catalogue": 'no catalogue here',
    "doctor_entete_provider": 'provider {provider}',
    "doctor_entete_provider_a_confirmer": 'provider {provider} (to confirm, step {step})',
    "doctor_n_etapes": '{count} steps are missing. Do them in this order.',
    "doctor_n_etapes_1": '1 step is missing.',
    "doctor_etape_apres": '(do step {step} first)',
    "doctor_etape_reconnexion": 'Then log out and log back in.',
    "doctor_a_savoir_titre": 'Good to know (no command fixes it)',
    "doctor_a_savoir_une_machine": 'Bring up only the machine of the lab you play:',
    "doctor_non_mesure": '? Not measured: {label} ({detail}). Run dsoxlab doctor again.',
    "doctor_deja_pret": 'Already ready: {items}',
    "doctor_tout_pret": 'Everything is ready. {count} required checks pass.',
    "doctor_tout_pret_1": 'Everything is ready. 1 required check passes.',
    "doctor_facultatif_installe": 'Optional here, installed: {items}',
    "doctor_facultatif_conseil": '{label}: {detail}. To start: {hint}',
    "doctor_zellij_seul": 'Zellij alone, for dsoxlab tui (no sudo): dsoxlab doctor --fix --zellij',
    "doctor_facultatif_absent": 'Optional here: {items}. Install them too: dsoxlab doctor --fix --clients',
    "doctor_mises_en_garde": '{count} warnings on green lines: dsoxlab doctor -v',
    "doctor_mises_en_garde_1": '1 warning on a green line: dsoxlab doctor -v',
    "doctor_tout_corriger": 'Fix everything at once:',
    "detail_docker_groupe": 'your account is not in the docker group, so the daemon refuses it ({detail})',
    "check_groupes": 'kvm and libvirt groups',
    "check_efi": 'EFI firmware',
    "check_cle_ssh": 'Catalogue SSH key',
    "check_ssh_include": '~/.ssh/config Include',
    "detail_terraform_depasse": 'A newer version exists ({latest}). It is not required.',
    "detail_collections_apres_ansible": '{count} collection(s) required: checked once Ansible is installed',
    "detail_groupes_ok": 'your account can reach libvirt and /dev/kvm',
    "detail_groupes_apres_kvm": 'groups to join once libvirt is installed: {groups}',
    "detail_groupes_reconnexion": 'you are in {groups}, but this session was opened before: log out and back in',
    "detail_groupes_manquants": 'your account is not in {groups}: libvirt refuses it without sudo',
    "detail_efi_apres_kvm": 'checked once libvirt is installed',
    "detail_efi_absent": 'no EFI firmware without Secure Boot found: provision cannot start a machine',
    "detail_incus_sans_paquet": "not found, and not packaged in this distribution's base repositories",
    "detail_cle_ssh_absente": '{path} is missing: provision cannot put a key on the machines',
    "detail_ssh_include_absent": '~/.ssh/config does not read ~/.ssh/config.d/: `ssh <machine>` will fail',
    "detail_pool_apres_kvm": "pool '{pool}' checked once libvirt is installed",
    "check_libvirt_pool": "libvirt pool",
    "check_iso_tool":     "genisoimage",
    "check_labs":     "Labs detected",
    "check_lab_home": "LAB_HOME",
    "check_hw_virt":  "Hardware virtualization",
    "check_cpu_arch": "CPU architecture",
    "check_resources": "RAM / disk resources",
    "check_bridge_name": "Network bridge name",
    "detail_bridge_name_ok":
        "{bridge} ({length}/{limit} characters)",
    "detail_bridge_name_absent":
        "this provider creates no interface on this machine",
    "detail_bridge_name_too_long":
        "infra.network « {network} » produces « {bridge} », {length} characters "
        "where the kernel accepts {limit}: the network cannot start, and the "
        "failure only shows up once the base image has been downloaded",

    "detail_shell_always":   "always available",
    "check_incus_pool": "Incus pool",
    "detail_incus_pool_absent":
        "pool '{pool}' does not exist: incus was never initialised, and "
        "'provision' will fail",
    "detail_incus_pool_muet":
        "cannot list incus pools: state unknown",
    "detail_incus_missing":  "not found",
    "detail_incus_ok":       "client {version}, daemon ok",
    "detail_incus_daemon_down": "client {version}, daemon inactive",
    "detail_incus_no_group": "client {version}, user not in the incus group (re-login required)",
    "detail_incus_no_init":  "client {version}, daemon ok but not initialised",
    "detail_kvm_daemon_err": "virsh present but error (daemon stopped?)",
    "err_efi_loader_introuvable":
        "libvirt exposes no usable EFI firmware on this machine. Install the "
        "OVMF package (e.g. apt install ovmf, dnf install edk2-ovmf), then check "
        "with: virsh domcapabilities | grep -A3 '<loader'.",
    "detail_kvm_trop_ancien":
        "libvirt {trouve}: dsoxlab requires {minimum} at least. Below that, the "
        "automatically selected EFI firmware does not survive the Terraform "
        "provider reading the XML back, and provision fails on \"Provider "
        "produced inconsistent result after apply\" without naming the cause.",
    "detail_kvm_version_illisible":
        "libvirt version unreadable in virsh's answer ({sortie}): no way to tell "
        "whether it is supported.",
    "detail_tf_providers":
        "{providers} (pinned by terraform init)",
    "detail_tf_providers_absents":
        "no provider pinned yet: provision has not run for this repository.",
    "detail_kvm_missing":    "virsh not found: provision cannot create any machine",
    "detail_pytest_missing": "not found",
    "detail_pytest_bundled": "bundled with dsoxlab",
    "detail_pytest_via":     "via {cmd}",
    "detail_provider_unresolved": "declared candidates: {candidates}, none selected",
    "detail_provider_aucun_compatible":
        "declared candidates: {candidates}, none can run on this machine "
        "without hardware virtualization (see \"Hardware virtualization\" "
        "below). Shell labs still work.",
    # ── git and docker: two tools nothing declared ──────────────────────────
    "check_git": "git",
    "check_docker": "Docker",
    "check_zellij": "Zellij",
    "etape_zellij": "Install Zellij, the release checked against its SHA256",
    "detail_zellij_missing":
        "zellij is missing: 'run --immersive' falls back to the ordinary session",
    "detail_zellij_muet":
        "zellij is present but does not answer: cannot tell whether it works",
    "detail_zellij_hors_path":
        "zellij is installed in {dossier} but that folder is not in your PATH",
    "zellij_install_trop_gros": "the downloaded file is larger than expected",
    "zellij_install_archive_sans_binaire": "the archive holds no zellij binary",
    "zellij_install_systeme": "Zellij is only installed on Linux here ({systeme}): the release dsoxlab downloads is a Linux binary. Install Zellij by its own instructions, https://zellij.dev/documentation/installation",
    "zellij_install_architecture":
        "no Zellij release for the {machine} architecture: install it by hand",
    "zellij_install_echec": "could not install zellij: {detail}",
    "zellij_install_somme":
        "SHA256 mismatch, nothing installed (expected {attendue}, got {obtenue})",
    "check_egress": "Outbound access",
    "detail_egress_absent":
        "no image mirror is reachable ({hosts}): provisioning will download an "
        "image and cloud-init will install packages, both will fail",
    "detail_egress_indetermine":
        "no template declares an image: nothing can be concluded",
    "reason_egress_sans_vm":
        "Outbound access is informational: this repository provisions no VM.",
    "detail_git_missing":
        "git is missing: 'dsoxlab catalog add' clones a repository and cannot "
        "work without it",
    "detail_git_muet":
        "git is present but does not answer: cannot tell whether it works",
    "detail_docker_missing":
        "docker is missing: labs declaring runtime.services cannot start",
    "detail_docker_muet":
        "docker is present but does not answer: cannot tell whether the engine "
        "works",
    "detail_docker_daemon":
        "the docker client answers but the daemon does not: check that it is "
        "started and that your account may talk to it",
    "reason_docker_no_services":
        "docker is informational: no lab in this repository declares "
        "runtime.services.",

    "detail_terraform_missing":
        "not found: `provision` cannot create the machines",
    "detail_terraform_broken":
        "present but `terraform version` fails: `provision` cannot use it",
    "detail_ansible_missing":
        "not found: `run` cannot play a vm lab's setup.yaml "
        "(ansible-runner does not install it)",
    "detail_ansible_ok":     "present",
    "detail_collections_aucune":
        "none beyond ansible.builtin",
    "detail_collections_ok":
        "1 collection required, installed",
    "detail_collections_ok_n":
        "{count} collections required, all installed",
    "detail_collections_non_mesure":
        "ansible-galaxy did not answer: cannot tell what is installed",
    "detail_collections_manquantes":
        "{names} is missing. The catalog requires it ({file}); ansible-core "
        "only ships ansible.builtin, and a collection is not a Python package",
    "detail_collections_sans_git":
        "dsoxlab does not install collections from Galaxy: the catalog must "
        "declare them in requirements.yml as Git sources (type: git, exact "
        "commit), dependencies included",
    "detail_collections_manquantes_n":
        "{names} are missing. The catalog requires them ({file}); ansible-core "
        "only ships ansible.builtin, and a collection is not a Python package",
    "detail_hw_virt_missing":
        "{device} is absent: no hardware virtualization, the vm labs cannot "
        "run on this machine. Enable VT-x/AMD-V in the BIOS, or nested "
        "virtualization in your hypervisor (machine powered off).",
    "detail_hw_virt_nested_named":
        "{device} is absent and this system is itself running inside a virtual "
        "machine ({hypervisor}): nested virtualization is unavailable, so the "
        "vm labs cannot run here. It is enabled on the HOST hypervisor, with "
        "this machine powered off: nothing to change inside it.",
    "detail_hw_virt_nested":
        "{device} is absent and this system is itself running inside a virtual "
        "machine: nested virtualization is unavailable, so the vm labs cannot "
        "run here. It is enabled on the HOST hypervisor, with this machine "
        "powered off: nothing to change inside it.",
    "detail_hw_virt_bare_metal":
        "{device} is absent on a physical machine: hardware virtualization is "
        "off, so the vm labs cannot run here. Enable VT-x/AMD-V in the BIOS or "
        "UEFI setup.",
    "detail_hw_virt_denied":
        "{device} exists but this user cannot open it: `provision` cannot "
        "start any VM (re-login required after joining the kvm group)",
    "detail_cpu_arch_mismatch":
        "this machine is {machine}, but the {provider} images packaged with "
        "dsoxlab only exist in {archs}: the vm labs cannot boot here",
    "detail_cpu_arch_unknown":
        "machine architecture could not be determined",
    "detail_resources_ram":
        "RAM {avail} MB free / {need} MB declared",
    "detail_resources_ram_unknown":
        "RAM: /proc/meminfo unreadable, nothing measured",
    "explain_qemu_img_absent":
        "Known cause: `qemu-img` is missing, so libvirt can only create raw "
        "volumes: every qcow2 volume of the plan fails at once. On Debian and "
        "Ubuntu it lives in `qemu-utils`, which is only a *recommendation* of "
        "qemu-system-x86: an install made with --no-install-recommends leaves it out.",
    "explain_pool_full":
        "Known cause: the libvirt storage pool is full. qcow2 disks grow with use, "
        "so a pool that was enough yesterday can run short today. Check what is "
        "left, then free space or destroy a lab infrastructure you no longer use:",
    "detail_resources_disk":
        "pool {pool} {avail} GB free / {need} GB declared (nominal sizes)",
    "detail_resources_disk_unknown":
        "pool {pool}: not answering, disk space not measured",
    "detail_resources_disk_unprobed":
        "disk: this tool cannot measure the {provider} storage pool",
    "detail_resources_join": "; ",
    "detail_pool_missing":
        "the `{pool}` pool does not exist: `provision` will fail with "
        "\"Pool Not Found\"",
    "detail_pool_inactive":
        "the `{pool}` pool is defined but never started: `provision` will fail "
        "with \"storage pool is not active\"",
    "detail_pool_unknown":
        "virsh did not answer: not verified, nothing is proven either way",
    "explain_apparmor_denied":
        "Known cause: AppArmor denies the VM disks. virt-aa-helper cannot "
        "resolve a disk declared by pool reference, so none of them enters the "
        "domain profile. Grant the permission, including the `k` right "
        "(without it: \"Failed to lock byte 100\"):",
    "explain_pool_not_found":
        "Known cause: the libvirt storage pool does not exist. A fresh install "
        "declares none. Create it:",
    "explain_pool_inactive":
        "Known cause: the libvirt storage pool exists but was never started. "
        "Defining a pool is not enough, nothing can be written to it until it "
        "runs. Start it:",
    "explain_domain_exists":
        "Known cause: an earlier provisioning failed AFTER defining this "
        "machine, so it never entered the Terraform state and `destroy` cannot "
        "see it. Remove it by hand:",
    "detail_iso_tool_missing":
        "not found: incus builds the agent:config CD-ROM on the host, "
        "without it no VM starts",
    "detail_unknown_error":  "unknown error",
    "detail_labs_count":     "{count} labs",

    # ── doctor — why a component is informational here ───────────────────────
    "doctor_note_no_vm":
        "No lab in this repo uses a VM: the hypervisors above are informational.",
    "doctor_note_other_providers":
        "Active provider: {provider}. The other hypervisors are informational.",
    "doctor_note_remote_provider":
        "Provider {provider} runs in the cloud: no local hypervisor needed.",
    "doctor_note_aucun_provider_compatible":
        "This repo's VM labs cannot run on this machine: it has no hardware "
        "virtualization, and the catalog declares no remote provider. Shell "
        "labs still work. For VM labs, enable virtualization (see above) or "
        "use another machine.",

    "doctor_note_provider_unresolved":
        "This repo has labs that require a VM, and no provider is selected. "
        "Pick one with [bold]dsoxlab use --provider <name>[/bold]: until then, "
        "none of those labs can run.",

    # ── doctor — fix ──────────────────────────────────────────────────────────
    "fix_nothing": "No remediation needed.",
    "doctor_json_sans_fix":
        "--json and --fix cannot be combined: the remediation commands write to "
        "standard output, which would leave the document unreadable. Run "
        "`dsoxlab doctor --json` to read the diagnosis, then `dsoxlab doctor "
        "--fix` to act on it.",
    "opt_doctor_yes": 'With --fix: run the plan without asking for confirmation',
    "opt_doctor_clients": 'With --fix: also install the optional components (Docker, Incus, Zellij)',
    "opt_doctor_all": 'With --fix: install every supported component (KVM, Docker, Incus, Zellij, Terraform, Ansible)',
    "opt_doctor_zellij": 'With --fix: install Zellij alone (for dsoxlab tui), without sudo and without any other component',
    "doctor_zellij_exclusif": '--zellij installs Zellij alone: do not combine it with --clients or --all, which already include it.',
    "doctor_profil_sans_fix": '--clients, --all and --zellij only choose what --fix installs: add --fix.',
    "fix_plan_composants": 'Playbook components: {composants} (already in place: left unchanged)',
    "opt_doctor_verbose": 'Show every check, and the warnings on green lines',
    "fix_plan_titre": 'Plan: {count} step(s). Each one is checked again right after; the first failure stops everything.',
    "fix_plan_sans_sudo": 'Without sudo, run by dsoxlab:',
    "fix_plan_root": 'With sudo, by the workstation playbook (your sudo password is asked once):',
    "fix_mot_de_passe_sudo": 'sudo password (asked once, never stored): ',
    "fix_plan_reconnexion": '(log in again afterwards)',
    "fix_plan_manuelles": 'To do yourself (never run automatically):',
    "fix_plan_a_savoir": 'Not handled: {label} (see "Good to know").',
    "fix_rien_a_lancer": 'Nothing --fix can run: the remaining steps are yours to do (see above).',
    "fix_needs_yes": 'Nothing was run: this shell has no terminal to confirm the plan. Add --yes to run it.',
    "fix_confirmer": 'Run these {count} step(s)?',
    "fix_annule": 'Nothing was run.',
    "fix_pas_d_ansible": 'ansible-playbook is not available: the sudo steps are shown below, to paste in a terminal.',
    "fix_playbook": 'Workstation playbook: {path}',
    "fix_etape_ok": '{step}. {label}: done, checked again.',
    "fix_playbook_ko_etapes_ok": 'The workstation playbook failed (code {code}), although every step above checks out: one of its other tasks broke. Its output is above.',
    "fix_etape_ko": '{step}. {label}: failed (code {code}).',
    "fix_repli": "The command failed (code {code}): trying the fallback declared by the catalog.",
    "fix_etape_non_verifiee": '{step}. {label}: the command succeeded, but the check is still not green.',
    "fix_arret": 'Stopped. Remaining steps: {steps}. Fix the cause, then run again: dsoxlab doctor --fix',
    "fix_bloc_root": 'Paste these sudo steps in a terminal, in this order:',
    "fix_reconnexion_finale": 'Log out and back in before running doctor again: the groups you were just added to only apply to a new session.',
    "fix_plan_ansible_d_abord": 'Ansible is installed first, without sudo: uv tool install ansible-core',
    "fix_installe_ansible": 'Installing Ansible first (uv tool install ansible-core): the workstation playbook needs it.',
    "fix_plan_reverifiees": 'Checked again after the playbook (they were waiting for it):',
    "fix_attendue_ok": '{step}. {label}: checked after the playbook, ready.',
    "fix_attendue_ko": '{step}. {label}: still missing after the playbook: run dsoxlab doctor to see what to do.',
    "fix_needs_relogin":
        "{label}: fixed, but the change only takes effect after you log out "
        "and back in. This line will stay red until then; it is not a failure.",
    "fix_needs_reboot":
        "{label}: fixed, but the change only takes effect after a reboot. "
        "This line will stay red until then; it is not a failure.",
    "fix_rerun":   "Run [bold]dsoxlab doctor[/bold] again to verify.",

    # ── console — labs table ──────────────────────────────────────────────────
    "no_labs_found":     "No labs found.",
    "table_labs_title":  "Available labs",
    "col_section":       "Section",
    "col_id":            "ID",
    "col_title":         "Title",
    "col_level":         "Level",
    "col_runtime":       "Runtime",
    "col_duration":      "Duration",
    "col_skills":        "Skills",
    "col_score":         "Score",
    "col_type":          "Type",
    "col_bloc":          "Bloc",

    # ── console — progress ────────────────────────────────────────────────────
    "progress_table_title":  "Progression by bloc",
    "col_bloc_num":          "Bloc",
    "col_bloc_done":         "Done",
    "col_bloc_avg":          "Avg score",
    "col_challenge":         "Challenge",
    "col_capstone":          "Capstone",
    "progress_validated":    "[green]✔ validated[/green]",
    "progress_pending":      "[dim]-[/dim]",
    "progress_no_labs":      "No labs found for this context (use [bold]dsoxlab use <section>[/bold] first).",

    # ── console — next ────────────────────────────────────────────────────────
    "next_suggestion":   "Next recommended: [bold cyan]{lab_id}[/bold cyan] ({title})",
    "next_all_done":     "[green]All labs validated in this context![/green] Run [bold]dsoxlab progress[/bold] for a summary.",
    "remediation_labs_aucun_catalogue":
        "dsoxlab demo, or dsoxlab catalog add linux",
    "remediation_labs_illisibles":
        "dsoxlab list-labs names the offending files",
    "labs_illisibles":
        "{count} of {vus} lab.yaml files could not be read: those labs are "
        "invisible to every command.",
    "labs_illisibles_suite":
        "Fix the contract in those files, then run again. The log keeps the "
        "detail: dsoxlab support",
    "catalogue_sans_lab":
        "This catalog holds no lab ({path}). Check that it declares its labs "
        "under labs/.",
    "aucun_catalogue_actif":
        "No active catalog. Try dsoxlab demo for a first lab, or dsoxlab "
        "catalog add linux for a full course.",
    "next_contexte_vide": "No lab matches the active context \"{label}\", while the catalog has some.\nTo see everything: dsoxlab use --reset",
    "next_catalogue_vide":
        "This catalog holds no lab. Check how it was installed: dsoxlab doctor",

    # ── console — lab detail ──────────────────────────────────────────────────
    "field_section":    "[bold]Section:[/bold]",
    "field_title":      "[bold]Title:[/bold]",
    "field_level":      "[bold]Level:[/bold]",
    "field_runtime":    "[bold]Runtime:[/bold]",
    "field_duration":   "[bold]Duration:[/bold]",
    "field_difficulty": "[bold]Difficulty:[/bold]",
    "field_distros":    "[bold]Distros:[/bold]",
    "field_skills":     "[bold]Skills:[/bold]",
    "field_doc":        "[bold]Doc:[/bold]",
    "field_transfer_of": "[bold]Transfer variant of:[/bold]",
    "field_publication": "[bold]Publication:[/bold]",
    "field_track":      "[bold]Track:[/bold]",
    "field_certifs":    "[bold]Certifs:[/bold]",
    "field_type":       "[bold]Type:[/bold]",
    "field_type_bloc":  "bloc {bloc}",
    "field_bloc":       "[bold]Bloc:[/bold]",
    "field_status":     "[bold]Status:[/bold]",
    "field_validation": "[bold]Validation:[/bold]",
    "val_functional":   "functional",
    "val_security":     "security",
    "val_persistence":  "persistence",

    # ── console — structure ───────────────────────────────────────────────────
    "tree_structure_title": "[bold]Structure validation[/bold]",

    # ── console — doctor ──────────────────────────────────────────────────────
    "doctor_table_title":    "Required for this repo",
    "doctor_optional_title": "Informational: not required here",
    "doctor_choose_title": "Hypervisors: one is required, none selected",
    "doctor_choose_hint":
        "This repo has labs that require a VM. Pick a provider with "
        "[bold]dsoxlab use --provider <name>[/bold], then run doctor again: it "
        "will only diagnose that one. [bold]--fix[/bold] installs nothing until "
        "the choice is made, since one is needed and not both.",
    "doctor_optional_hint":
        "These components block nothing in this repo: [bold]--fix[/bold] "
        "leaves them alone. Install them only if you want that provider.",
    "col_component":      "Component",
    "col_status":         "Status",
    "col_detail":         "Detail",
    "col_remediation":    "Remediation",
    "status_ok":          "[green]✔[/green]",
    "status_ko":          "[red]✘[/red]",
    "status_present":     "[green]installed[/green]",
    "status_absent":      "[dim]absent[/dim]",
    "status_choose":      "[yellow]to be chosen[/yellow]",
    "status_unknown":     "[yellow]?[/yellow]",
    "doctor_fix_hint":    "ℹ Use [bold]dsoxlab doctor --fix[/bold] to attempt automatic remediation.",
    "doctor_manual_hint":
        "ℹ [bold]--fix[/bold] cannot repair what is missing: apply the "
        "remediation shown above by hand.",

    # ── console — check result ────────────────────────────────────────────────
    "check_result_title":       "Result: {lab_id}",
    "check_result_tests_passes": "{passed}/{total} tests",
    "check_result_hint_used":   "1 hint used, [yellow]-{cost} pts[/yellow]",
    "check_result_hints_used":  "{count} hints used, [yellow]-{cost} pts[/yellow]",

    # ── console — hint ────────────────────────────────────────────────────────
    "hint_panel_title": "[bold]Hint[/bold]",
    "hint_label":       "💡 Hint {index}/{total}",
    "hint_costs":       "[dim]Cost: [red]-{cost} pts[/red]   Total hint penalty: [red]-{total} pts[/red][/dim]",

    # ── console — scores ──────────────────────────────────────────────────────
    "no_scores":         "No results recorded.",
    "scores_table_title":"Recorded scores",
    "col_lab":           "Lab",
    # "col_score" is already defined in the "columns" section above —
    # redefining it here silently overrode the first value (F601).
    "col_tests":         "Tests",
    "col_hints":         "Hints",
    "col_validated_at":  "Validated on",

    # ── infra — libvirt ───────────────────────────────────────────────────────
    "libvirt_domain_not_found":
        "No libvirt domain matches host '{host}'. Names tried: {tried}. "
        "Existing domains: {domains}.",
    "libvirt_no_domain": "none",

    # ── Errors raised outside cli.py ──────────────────────────────────────────
    # The CLI renders these through `error(str(exc))`, so an exception message
    # IS interface text — as much as a `help=`. They used to live hardcoded in
    # French inside infra/, runtimes/, services/ and templates/, and came out
    # untranslated under DSOXLAB_LANG=en. That is exactly the path a learner
    # walks when something breaks.
    "err_terraform_missing":
        "terraform is not on your PATH: it provisions the machines of vm labs.\n"
        "Install it: https://developer.hashicorp.com/terraform/install",
    "err_terraform_host_unsupported":
        "--host is not implemented for provider '{provider}'.",
    "err_ansible_runner_missing":
        "ansible-runner is not installed. Run: "
        "uv tool install --force --with ansible-runner dsoxlab "
        "or: pipx inject dsoxlab ansible-runner",
    "err_ansible_playbook_missing":
        "ansible-playbook was found neither on your PATH nor next to "
        "dsoxlab: a lab cannot play its setup.yaml without it. ansible-runner drives ansible-core but does "
        "not install it. Run: uv tool install ansible-core",
    "err_ansible_playbook_file_missing": "Playbook not found: {path}",
    "err_credentials_loader_unsupported":
        "No credentials loader for provider '{provider}'. "
        "See src/dsoxlab/infra/credentials.py.",
    "err_credentials_outscale_file":
        "File {path} is missing. Configure your Outscale credentials with "
        "'oapi-cli configure' (or write the JSON by hand).",
    "err_credentials_outscale_json": "{path}: invalid JSON ({error}).",
    "err_credentials_profile_unknown":
        "Profile '{profile}' not found in {path}. Available profiles: "
        "{profiles}. Set it through meta.yml: {option}, or {env}=<name>.",
    "err_credentials_profile_unknown_plain":
        "Profile '{profile}' not found in {path}. Profiles: {profiles}.",
    "err_credentials_fields_required":
        "Profile '{profile}' in {path}: {fields} are required.",
    "err_credentials_aws_file":
        "File {path} is missing. Configure it with 'aws configure'.",
    "err_credentials_gcp_file":
        "File {path} is missing. Configure it with "
        "'gcloud auth application-default login'.",
    "err_credentials_azure_file":
        "File {path} is missing. Configure it with 'az login'.",
    "err_credentials_proxmox_file":
        "File {path} is missing. Create it by hand with a Proxmox API token "
        "(api_url, token_id, token_secret).",
    "err_inventory_not_provisioned":
        "No host has an address: the lab infrastructure is not provisioned.",
    "err_inventory_target_unknown":
        "target_fqdn '{fqdn}' is not in the list of known hosts: {known}",
    "err_inventory_role_unknown":
        "role '{role}' → '{fqdn}' is not in the list of known hosts: {known} "
        "(host not declared in meta.yml, or not provisioned).",
    "cloud_init_degrade":
        "{host}: cloud-init finished with an error (code {code}). The packages "
        "it installs on first boot may be missing, and labs relying on them "
        "will fail. Detail:\n{detail}",
    "cloud_init_sans_detail": "cloud-init said nothing more.",
    "err_host_ready_timeout":
        "{fqdn} is unreachable over SSH after {timeout}s "
        "(cloud-init too slow, or the VM failed to boot).",
    "err_snapshot_provider_unsupported":
        "Snapshots are not implemented yet for provider '{provider}'. "
        "See src/dsoxlab/infra/snapshot/__init__.py to add a backend.",
    "err_snapshot_no_disk":
        "Snapshot '{snapshot}' of domain {domain} froze no disk: there is "
        "nothing to roll back to. Take it again with dsoxlab run.",
    "err_snapshot_no_base":
        "Snapshot '{snapshot}' of domain {domain}: cannot tell which disk "
        "'{disk}' overlays. Rolling back would throw away the wrong file.",
    "err_snapshot_no_capacity":
        "libvirt does not report the size of {path}: an overlay cannot be "
        "recreated without it.",
    "err_snapshot_not_top_layer":
        "Snapshot '{snapshot}' is no longer the top layer of {domain} disk "
        "'{disk}': it writes to {found}, the snapshot created {expected}. "
        "Rolling back here would drop changes the snapshot never covered.",
    "err_vm_snapshot_required":
        "Lab {lab_id} declares snapshot_required: true and the checkpoint "
        "could not be taken on {host}: {error}\n"
        "The lab is NOT started, because it would run without the safety net "
        "it asks for. Either fix the hypervisor, or declare "
        "snapshot_required: false in its lab.yaml.",
    "err_runtime_unavailable":
        "Runtime '{runtime}' is not available on this machine. Install the "
        "dependencies (`dsoxlab instructor bootstrap`), or pick a lab that "
        "runs on another runtime.",
    "err_runtime_type_unknown": "Unknown RuntimeType: {rt_type}",
    "err_service_network_failed":
        "Cannot create network '{name}':\n{detail}",
    "err_service_port_closed":
        "Service '{name}' did not open port {port} within {timeout}s.",
    "err_service_probe_failed":
        "Service '{name}' never answered « {probe} » within {timeout}s.",
    "err_service_start_failed":
        "Service '{name}' failed to start:\n{detail}",
    "err_service_post_start_failed":
        "Initialising service '{name}' failed on « {command} »:\n{detail}\n"
        "Container {container}: docker logs {container}",
    "err_service_container_stopped":
        "Service '{name}' is no longer running, so its initialisation cannot "
        "be played.\nContainer {container}, exited with code {code}.\n"
        "Last lines:\n{logs}",
    "err_vm_setup_missing":
        "Lab {lab_id} must ship setup.yaml at its root (dsoxlab contract for "
        "runtime: vm). Expected file: {path}",
    "err_vm_reset_hote_muet":
        "{host} did not answer over SSH after returning to the restore point of {lab_id}: {error}\n"
        "The machine was restarted but setup.yaml was not replayed. "
        "Check it with dsoxlab infra status, then run dsoxlab reset {lab_id} again.",
    "err_vm_setup_failed":
        "setup.yaml failed for {lab_id} on target '{target}' (rc={rc}, status={status}).{detail}",
    "cmd_logs_help": "Inspect local Ansible diagnostics.",
    "cmd_logs_list": "List retained Ansible traces.",
    "cmd_logs_show": "Read a local Ansible trace.",
    "logs_unavailable": "Trace unavailable or invalid identifier.",
    "logs_sensitive": "Local output may contain sensitive data. Review before sharing.",
    "cmd_config_help": "Manage local user preferences.",
    "cmd_config_get": "Read an effective preference.",
    "cmd_config_reset": "Remove a stored preference.",
    "cmd_config_set": "Set a supported user preference.",
    "cmd_config_show": "Show effective preferences and their sources.",
    "prefs_unknown": "Unknown preference: {setting}",
    "prefs_invalid": "Invalid preference: {setting}",
    "prefs_schema": "Unsupported or missing configuration schema.",
    "prefs_saved": "Preference saved. Environment overrides remain active.",
    "ansible_censored": "Output hidden by Ansible no_log.",
    "ansible_interrupted_trace": "Playbook interrupted.",
    "ansible_no_diagnostic": "No detailed output was available; check the host prerequisites and journal.",
    "ansible_sans_message": "(no message)",
    "ansible_tache_en_echec": "{tache} ({hote}, {cause}): {message}",
    "ansible_cause_injoignable": "unreachable",
    "ansible_cause_echec": "failed",
    "ansible_autres_echecs":
        "  … and {count} more failed task(s), see the trace",
    "ansible_trace_conservee":
        "  Full ansible output: {path}",
    "err_vm_cleanup_missing":
        "Lab {lab_id} must ship cleanup.yaml at its root (dsoxlab contract "
        "for runtime: vm). Expected file: {path}",
    "shell_playbook_task": "failed task",
    "err_shell_playbook_failed":
        "{playbook} failed for {lab_id} on localhost (rc={rc}, status={status}). "
        "The lab is not ready: fix the playbook, then run the command again.",
    "err_vm_cleanup_failed":
        "cleanup.yaml failed for {lab_id} on target '{target}' "
        "(rc={rc}, status={status}).{detail}",
    "err_vm_no_target":
        "Lab {lab_id} (runtime: vm) must declare at least one target under "
        "runtime.targets[] in lab.yaml.",
    "err_vm_target_unknown":
        "Target '{name}' is unknown for lab {lab_id}. "
        "Available targets: {available}",
    "err_vm_no_meta":
        "No meta.yml found walking up from {path}. "
        "dsoxlab cannot derive the inventory.",
    "err_vm_meta_invalid": "Invalid meta.yml: {path}",
    "err_lab_not_found": "Lab not found: {lab_id}",
    "err_template_terraform_missing":
        "No Terraform template for provider '{provider}'. "
        "Providers packaged in dsoxlab: {available}",
    "err_template_cloud_init_missing":
        "No cloud-init template for distribution '{distro}'. "
        "Packaged distros: {available}",

    # ── verrou d'écriture par dépôt (issue #81) ─────────────────────────────
    "lock_busy":
        "Another dsoxlab command is already working on this repository: "
        "« {command} » (PID {pid}, running for {age}). Nothing was changed.",
    "lock_busy_anonymous":
        "Another dsoxlab command is already working on this repository "
        "(lock: {path}). Nothing was changed.",
    "lock_busy_hint":
        "Wait for it to finish, or stop it. A lock left behind by a process "
        "that died is released on its own: there is no file to delete by hand.",

    # ── interruption d'une opération longue (issue #82) ─────────────────────
    "interrupt_notice_first":
        "Interruption requested. Letting the current step finish so nothing "
        "is left half-written. Press Ctrl-C again to stop right now.",
    "interrupt_notice_second":
        "Second interruption: stopping now.",
    "interrupt_resume":
        "Replay to pick up where it stopped: {cmd}",
    "interrupted_hard":
        "You interrupted twice, so the operation was killed rather than "
        "closed: what it left behind may be incomplete.",
    "interrupted_terraform_init":
        "Interrupted while downloading the Terraform provider. "
        "No resource was created.",
    "interrupted_terraform_apply":
        "Interrupted: Terraform stopped and saved its state. What it had "
        "already created is still there, and is known to the state.",
    "interrupted_terraform_destroy":
        "Interrupted: Terraform stopped and saved its state. Part of the "
        "infrastructure is still up.",
    "interrupted_ansible":
        "Interrupted: the playbook stopped mid-run. The machine may be "
        "partially configured; lab playbooks are idempotent.",
    "interrupted_services":
        "Interrupted while starting the lab services. A container may be up "
        "without having been initialised.",
    "interrupted_hosts_wait":
        "Interrupted while waiting for the machines to answer over SSH. "
        "The infrastructure itself is up.",
    "interrupted_bootstrap":
        "Interrupted while setting up the catalog's foundation. The machines are "
        "up, and the foundation is not recorded: dsoxlab provision picks it up "
        "here.",
    "interrupted_tests":
        "Interrupted: the tests were stopped. Nothing was recorded, so this "
        "run costs you no score.",
    "interrupted_session":
        "Interrupted: the lab session was closed. Your work is untouched.",
    "interrupted_unknown":
        "Interrupted by Ctrl-C.",
    # ── exam_passing_score — the verdict of a mock exam ───────────────────────
    "field_exam_score": "[bold]Pass mark:[/bold]",
    "col_verdict":   "Verdict",
    "verdict_pass":  "passed",
    "verdict_fail":  "failed",
    "exam_passed":
        "Exam passed: {pct}% of the scale, for a pass mark of {threshold}%.",
    "exam_failed_blocking": (
        "Test refused: you scored {pct}% of the scale, which clears the "
        "{threshold}% pass mark, and the test is refused all the same. A "
        "blocking check failed, and no score makes up for it:\n"
        "{checks}"
    ),
    # The same refusal when the total does NOT clear the mark: two things are
    # missing, and saying so keeps the learner from chasing only the one named.
    "exam_failed_blocking_et_score": (
        "Test refused for two reasons. A blocking check failed, and no score "
        "makes up for it:\n"
        "{checks}\n"
        "And your total, {pct}% of the scale, stays below the {threshold}% "
        "pass mark."
    ),

    "exam_failed":
        "Exam failed: {pct}% of the scale, below the {threshold}% pass mark. "
        "Replay the lab: dsoxlab reset, then dsoxlab run.",

    # ── unknown keys in a contract file ───────────────────────────────────────
    "stale_doc_header":
        "\n[bold red]Engine documentation copied here, and now false:[/bold red]",
    "doc_perimee_list_labs_avant":
        "{file}: \u00ab {excerpt} \u00bb is false since dsoxlab {since}: "
        "validate-structure reports on its own the labs it cannot load and the "
        "labs declared but missing. Link to the engine instead "
        "(dsoxlab docs/{page}).",
    "doc_perimee_status_joignabilite":
        "{file}: \u00ab {excerpt} \u00bb is false since dsoxlab {since}: "
        "`dsoxlab status` gives the state of a lab; host reachability is "
        "`dsoxlab infra status` (dsoxlab docs/{page}).",
    "doc_perimee_runtime_host":
        "{file}: \u00ab {excerpt} \u00bb: `runtime.host` was never read; the "
        "host is `runtime.targets[].host` (dsoxlab docs/{page}).",
    "doc_perimee_fixtures_a_plat":
        "{file}: \u00ab {excerpt} \u00bb is false since dsoxlab {since}: a "
        "fixture keeps its declared path under the workdir (dsoxlab docs/{page}).",
    "unknown_keys_header": "\n[bold red]Keys nothing reads:[/bold red]",
    "catalog_issues_header":
        "\n[bold red]Labs the engine cannot see:[/bold red]",
    "lab_yaml_illisible":
        "this lab.yaml exists but the engine cannot load it ({raison}), so it "
        "is absent from every other check, and from `list-labs`",
    "lab_yaml_illisible_position":
        "this lab.yaml exists but the engine cannot load it, so it is absent "
        "from every other check, and from `list-labs`. {raison} "
        "(line {ligne}, column {colonne})",
    "lab_declare_absent":
        "section `{section}` declares `{chemin}`, but there is no lab.yaml "
        "there: nothing will ever load it",
    "unknown_key":
        "'{field}' is not part of the contract. dsoxlab ignores it, so whatever "
        "you meant by it never happens. Remove it, or check docs/contract-v1.md.",
    "unknown_key_suggest":
        "'{field}' is not part of the contract, and dsoxlab ignores it. "
        "The closest key it does read at that level is '{suggestion}'.",

    # ── #138 : un exécutable absent se nomme, il ne se plante pas ──
    "err_executable_introuvable":
        '"{nom}" is not installed, or not on your PATH. dsoxlab needs it for this command; install it, then try again.',
    "err_fichier_introuvable":
        'File not found: "{nom}".',
    # ── #542 : le shell est resté dans un dossier supprimé (par un reset, par exemple) ──
    "err_dossier_courant_disparu":
        "The folder you are in no longer exists: it was deleted, then maybe "
        "created again (a reset does that). Go back into it with "
        '"cd {dossier}", then run the command again.',

    # ── #132 : un « 0 lab » muet oblige à chercher ailleurs ──
    "detail_labs_ecart":
        "{ecart} of the {presents} lab.yaml files on disk could not be loaded. `dsoxlab list-labs` names them and says why.",

    # ── #90 / #134 : la complétion sous un nom qui la nomme ──
    "cmd_completion_help":
        "Install or print the shell completion script.",

    # ── #90 / #134 : la complétion sous un nom qui la nomme ──
    "cmd_completion_install_help":
        "Install completion for the current shell (zsh, bash).",

    # ── #90 / #134 : la complétion sous un nom qui la nomme ──
    "cmd_completion_show_help":
        "Print the completion script on stdout, writing nothing.",

    # ── #90 / #134 : la complétion sous un nom qui la nomme ──
    "opt_completion_shell":
        "Shell to generate for (zsh, bash, fish). Default: the current shell.",

    # ── #90 / #134 : la complétion sous un nom qui la nomme ──
    "install_deprecie":
        "`dsoxlab install` is deprecated since 0.1.62 and will be removed in "
        "0.3.0. Use `dsoxlab completion install`, which does the same thing "
        "under a name that says it. The wrapper in ~/.local/bin is no longer "
        "written: `uv tool install` and `pipx` already put theirs there.",

    # ── fixtures refused at run time (runtimes/shell.py) ────────────────────
    "fixture_lab_injouable":
        "Lab '{lab}' cannot start: {count} declared fixture(s) cannot be "
        "copied. Without them the work directory would be empty, leaving "
        "nothing to do.",
    "fixture_introuvable":
        "'{fixture}' is declared in runtime.fixtures but missing from fixtures/",
    "fixture_hors_workdir":
        "'{fixture}' escapes the workdir: a fixture path is relative to "
        "fixtures/, with no '..' and no absolute path",
    # ── Compte et envoi des preuves ───────────────────────────────────────────
    'cmd_login_help':
        'Sign in to the portal this catalog declares, so proofs can be pushed',
    'cmd_logout_help':
        'Forget the local session for this portal',
    'cmd_push_help':
        'Send your recorded attempts to your account, merged with what it holds',
    'opt_login_no_browser':
        'No browser here: print the URL to open elsewhere, then paste back the URL you land on',
    'opt_push_history':
        'Show the last sends to the portal, kept on this machine, and stop there',
    'push_historique_vide':
        'No send recorded yet on this machine.',
    'push_historique_ligne':
        '{at}  {outcome}  +{added} / {duplicates} already there / {excluded} left out · total {total}, revision {revision} · {portal} · error: {error}',
    'push_historique_written':
        'written ',
    'push_historique_current':
        'current ',
    'push_historique_failed':
        'failed  ',
    'workspace_last_sync_written':
        'sent',
    'workspace_last_sync_current':
        'already up to date',
    'workspace_last_sync_failed':
        'refused',
    'workspace_last_sync':
        'Last send',
    'opt_push_dry_run':
        'Say what would be sent and stop there: nothing leaves this machine, and no session is needed',
    'login_ouvrir_cette_url':
        'Open this URL on a machine that has a browser. The page you land on '
        'will stay blank, or report that it cannot connect, and that is '
        'expected: in this mode nothing listens at the return address. Only '
        'the address you land on matters.',
    'login_entree_colle':
        '[Enter alone: paste the clipboard]',
    'login_presse_papiers_lu':
        'Clipboard read: {taille} characters.',
    'login_presse_papiers_vide':
        'The clipboard is empty: copy the code shown by the page, then press Enter.',
    'login_saisie_vide':
        'Nothing was typed: paste the code shown by the page, or type it.',
    'login_coller_le_retour':
        'Paste the address the browser ends up on, read from its address bar '
        '(or just the code)',
    'login_echoue':
        'Sign-in failed: {code}.',
    'login_ouvrir_puis_recopier':
        'Open this URL in a browser and sign in. The page you land on shows '
        'your code: copy it, and paste it below.',
    'sync_session_autre_portail':
        'The saved session for this issuer was obtained for a different '
        'portal: this catalog declares another API, OAuth domain or client. '
        'Nothing was sent. Sign in again if you trust this catalog.',
    'sync_retour_ambigu':
        'This catalog declares both learning.sync.callback_url and '
        'learning.sync.callback_port. Only one of them can be the registered '
        'return address: keep the one the OAuth client declares.',
    'sync_retour_absent':
        'This catalog declares no return address: set learning.sync.'
        'callback_url for a page that shows the code, or learning.sync.'
        'callback_port for a local loopback.',
    'login_echoue_suite':
        'The usual cause is a return URL that was cut short or rewritten on '
        'the way: copy it whole from the address bar, and run dsoxlab login '
        'again.',
    'login_port_occupe':
        'Port {port} is already in use, and it is the only one the portal accepts as a return address. Free it, or sign in with --no-browser.',
    'login_reussi':
        'Signed in to {portail}.',
    'login_ou_vit_le_jeton':
        'The session is kept under XDG_STATE_HOME, readable by you only, and never in the catalog. dsoxlab logout forgets it.',
    'logout_fait':
        'Local session for {portail} forgotten.',
    'logout_rien_a_faire':
        'No local session for this portal: nothing to do.',
    'logout_revocation':
        'This only erases the local file. To revoke the token itself, sign out from the portal in your browser.',
    'push_essai':
        '{preuves} attempt(s) would be sent. Nothing has left this machine.',
    'push_connectez_vous':
        'Run dsoxlab login first.',
    'push_charge_refusee_suite':
        'The portal keeps a bounded history. Hand the proof over as a file instead: dsoxlab export --out proof.json.',
    'push_refuse':
        'The portal refused the write: {statut} {code}.',
    'push_refuse_suite':
        'Nothing was written. Your local results are untouched.',
    'push_rejoue':
        'The portal had already recorded this very write: replayed, with no second effect.',
    'push_rien_a_ajouter':
        'The account already held exactly these {total} attempt(s): nothing written, revision {revision} unchanged.',
    'push_reussi':
        '{ajoutees} attempt(s) added. The account now holds {total}, at revision {revision}.',
    'push_doublons':
        '{doublons} attempt(s) were already on the account, and were left as they are.',
    'push_allege':
        '{degradees} older attempt(s) were sent without their per-criterion detail, so that your proofs fit the account limit. The detail is still in your local history.',
    'push_injoignable':
        'The portal did not answer. Nothing was written, so running dsoxlab push again is safe.',
    'push_conflit_persistant':
        'Someone wrote to this account while we were merging, three times in a row. Nothing was lost; run dsoxlab push again.',
    'push_operation_reutilisee':
        'The portal saw this write identifier used for different content. That is a defect in dsoxlab, not something to retry: please report it.',
    'push_compte_supprime':
        'This account has been deleted on the portal. Run dsoxlab logout to drop the local session.',
    'push_ecart_lab_absent_du_catalogue':
        '{count} attempt(s) were not sent: their lab is no longer in this catalog, renamed, moved or removed. The portal cannot file them, and sending them would hide every other attempt. Nothing to fix on your side.',
    'push_ecart_type_validation':
        '{count} attempt(s) were not sent: a validation lab defends a guide and grades nobody.',
    'push_ecart_type_inconnu':
        '{count} attempt(s) were not sent: the portal does not know their lab type.',
    'push_ecart_champ_hors_contrat':
        '{count} attempt(s) were not sent: a field falls outside what the portal accepts.',
    'push_ecart_catalogue_reserve':
        "{count} attempt(s) were not sent: this catalog's id falls in a namespace the portal reserves.",
    'push_ecart_compte_incoherent':
        '{count} attempt(s) were not sent: more tests passed than were played, or a score above its own scale.',
    'push_ecart_verdict_contradictoire':
        '{count} attempt(s) were not sent: validated with a failed test, which the portal refuses for the whole document.',
    'push_ecart_ligne_illisible':
        '{count} line(s) of the local history could not be read.',
    'push_ecart_document_illisible':
        'The local history could not be read at all: nothing was sent.',
    'sync_non_declare':
        'This catalog declares no synchronization, so there is nothing to sign in to and nothing to send. dsoxlab export writes the same proof to a file, with no account.',
    'sync_protocole_inconnu':
        'This catalog declares the protocol {declare}, which this version does not speak. Expected: {attendu}. Nothing was sent: a payload emitted at random would be accepted and then unreadable.',
    'sync_declaration_incomplete':
        "The learning.sync block of this catalog is incomplete: {champs} missing. This is for the catalog's author to fix.",
    'sync_url_refusee':
        'learning.sync.{champ} cannot be used: {raison}',
    'sync_sans_session':
        'No session for this portal: dsoxlab login opens one.',
    'sync_session_expiree':
        'The session for this portal has expired and could not be renewed. Run dsoxlab login again.',
    'sync_trop_de_lignes':
        'The account would hold {lignes} attempts, above the {max} the portal keeps. It refuses in one block rather than truncating.',
    'sync_charge_trop_grosse':
        'The payload weighs {taille} bytes, above the {max} the portal accepts.',
    'sync_charge_compressee_trop_grosse':
        'Compressed, the payload weighs {taille} bytes, above the {max} the portal stores.',
    'sync_corps_trop_gros':
        'The request body weighs {taille} bytes, above the {max} allowed.',

    # ── vm : une VM en une commande (#401) ─────────────────────────────────
    'cmd_vm_help':
        'One-command VMs, without a meta.yml: create, ssh, list, destroy.',
    'cmd_vm_create_help':
        'Create a VM and return once it answers over SSH. No file to write.',
    'cmd_vm_ssh_help':
        'Open an SSH session on a VM.',
    'cmd_vm_list_help':
        'The VMs created by vm create, with their size and address.',
    'cmd_vm_destroy_help':
        'Destroy a VM and everything created for it.',
    'arg_vm_nom':
        'VM name: lowercase letters, digits and dashes. It becomes <name>.lab.',
    'opt_vm_distro':
        'Distribution.',
    'opt_vm_ram':
        'Memory, in MB.',
    'opt_vm_cpu':
        'Number of vCPUs.',
    'opt_vm_disk':
        'System disk size, in GB.',
    'opt_vm_extra_disk':
        'Size of a second empty disk (/dev/vdb), in GB. 0: none.',
    'opt_vm_provider':
        'kvm or incus. Default: kvm if available, else incus.',
    'vm_nom_refuse':
        '« {nom} » cannot be a VM name: lowercase letters, digits and dashes only, starting with a letter, 32 characters at most.',
    'vm_inconnue':
        'No VM named « {nom} ».',
    'vm_connues':
        'Known VMs: {noms}',
    'vm_distro_inconnue':
        'Unknown distribution « {distro} ». Available: {distros}.',
    'vm_aucun_hyperviseur':
        'No hypervisor found on this machine: neither KVM (virsh and /dev/kvm) nor Incus.',
    'vm_aucun_hyperviseur_suite':
        'dsoxlab doctor --fix installs KVM and libvirt.',
    'vm_provider_inconnu':
        'Provider « {provider} » cannot create a VM here. Available: {providers}.',
    'vm_existe_deja':
        'A VM named « {nom} » already exists ({dossier}).',
    'vm_existe_deja_suite':
        'To connect: dsoxlab vm ssh {nom}. To start over: dsoxlab vm destroy {nom}.',
    'vm_machine_deja_la':
        'A machine named « {machine} » already exists in {provider}, created by something else (a catalog?). Pick another name.',
    'vm_aucun_sous_reseau':
        'No free subnet left between 10.10.100.0/24 and 10.10.199.0/24.',
    'vm_cle_echouee':
        'The VM SSH key could not be created: {sortie}',
    'vm_creation':
        'VM {nom}: {distro}, {ram} MB, {cpu} vCPU, {disk} GB, on {provider}, network {cidr}.',
    'vm_echec_suite':
        'Some resources may already exist. To remove them: dsoxlab vm destroy {nom}',
    'vm_prete':
        'VM {nom} is ready ({ip}).',
    'vm_prete_suite':
        'Connect: dsoxlab vm ssh {nom}, or ssh {fqdn}.',
    'vm_aucune':
        'No VM created with dsoxlab vm create.',
    'vm_titre_liste':
        'VMs',
    'vm_col_nom':
        'Name',
    'vm_col_provider':
        'Provider',
    'vm_col_distro':
        'Distribution',
    'vm_col_taille':
        'Size',
    'vm_col_adresse':
        'Address',
    'vm_taille':
        '{ram} MB · {cpu} vCPU · {disk} GB',
    'vm_detruite':
        'VM {nom} destroyed, and its files removed.',
}
