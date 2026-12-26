#include <filesystem>
#include <fstream>
#include <malloc.h>
#include <string.h>
#include <thread>

#include <mocha/mocha.h>

#include "config.hpp"
#include "utils.hpp"

/**
    Mandatory plugin information.
    If not set correctly, the loader will refuse to use the plugin.
**/
WUPS_PLUGIN_NAME("WiiUPresence");
WUPS_PLUGIN_DESCRIPTION("Discord WiiU Presence for the Wii U.");
WUPS_PLUGIN_VERSION(VERSION);
WUPS_PLUGIN_AUTHOR("Flaming19 & Heivoli-dev");
WUPS_PLUGIN_LICENSE("GPL");

WUPS_USE_WUT_DEVOPTAB();           // Use the wut devoptabs
WUPS_USE_STORAGE("wiiu_presence"); // Unique id for the storage api

// Create miscellanious variables
std::jthread tthread;
int elapsed;
std::string app    = "";


// WiiU-Presence fork, 2026-12-26. Only send to the configured computer.
void Broadcast(const std::string& packet) {
    if (!config.ip.value || config.ip.value == UINT32_MAX) return;
    int sock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    if (sock < 0) return;
    sockaddr_in dest {};
    dest.sin_family = AF_INET;
    dest.sin_port = htons(config.port.value);
    dest.sin_addr.s_addr = inet_addr(IpToString(config.ip.value).c_str());
    sendto(sock, packet.c_str(), packet.size(), 0, reinterpret_cast<sockaddr*>(&dest), sizeof(dest));
    close(sock);
}

void GameLoop(std::stop_token stoken) {
    const auto title = ReplaceSlashN(GetAppTitle(ENGLISH, true));
    while (!stoken.stop_requested() && config.enabled.value) {
        if (!app.empty()) {
            Broadcast("WUP1\n" + std::to_string(time(nullptr) - elapsed) + "\n" + title + "\n" + app);
        }
        // Five second interval
        for (int i=0; i<5 && !stoken.stop_requested() && config.enabled.value; i++) {
            std::this_thread::sleep_for(std::chrono::milliseconds(1000));
        }
    }
    return;
}

void ConfigMenuClosedCallback() {
    WUPSStorageAPI::SaveStorage();

    app = GetXmlTag("shortname_en") == "Health and Safety Information" ? "Homebrew Application" : ReplaceSlashN(GetAppTitle(config.lang.value, config.title.value));


    if (tthread.joinable()) {
        tthread.request_stop();
        tthread.join(); // Wait for thread to finish before starting a new one
    }

    if ((config.enabled.value && !(config.cod.value && app.find("Call of Duty") != std::string::npos))) {
        tthread = std::jthread(GameLoop);
    }
}

INITIALIZE_PLUGIN() {
    Mocha_InitLibrary();

    WUPSConfigAPIOptionsV1 configOptions = {.name = "WiiU Presence"};
    WUPSConfigAPI_Init(configOptions, ConfigMenuOpenedCallback, ConfigMenuClosedCallback);
    WUPSStorageAPI::GetOrStoreDefault(config.enabled.id, config.enabled.value, config.enabled.def);
    WUPSStorageAPI::GetOrStoreDefault(config.net_id.id, config.net_id.value, config.net_id.def);
    WUPSStorageAPI::GetOrStoreDefault(config.timeset.id, config.timeset.value, config.timeset.def);
    WUPSStorageAPI::GetOrStoreDefault(config.ctrl.id, config.ctrl.value, config.ctrl.def);
    WUPSStorageAPI::GetOrStoreDefault(config.small_img.id, config.small_img.value, config.small_img.def);
    WUPSStorageAPI::GetOrStoreDefault(config.dst.id, config.dst.value, config.dst.def);
    WUPSStorageAPI::GetOrStoreDefault(config.title.id, config.title.value, config.title.def);
    WUPSStorageAPI::GetOrStoreDefault(config.lang.id, config.lang.value, config.lang.def);
    WUPSStorageAPI::GetOrStoreDefault(config.ip.id, config.ip.value, config.ip.def);
    WUPSStorageAPI::GetOrStoreDefault(config.ip_filter.id, config.ip_filter.value, config.ip_filter.def);
    WUPSStorageAPI::GetOrStoreDefault(config.port.id, config.port.value, config.port.def);
    WUPSStorageAPI::GetOrStoreDefault(config.cod.id, config.cod.value, config.cod.def);
    WUPSStorageAPI::SaveStorage();

}

ON_APPLICATION_START() {
    app = GetXmlTag("shortname_en") == "Health and Safety Information" ? "Homebrew Application" : ReplaceSlashN(GetAppTitle(config.lang.value, config.title.value)); 

    elapsed = time(nullptr);


    if (tthread.joinable()) {
        tthread.request_stop();
        tthread.join(); // Wait for thread to finish before starting a new one
    }
    if (config.enabled.value && !(config.cod.value && app.find("Call of Duty") != std::string::npos)) tthread = std::jthread(GameLoop);
}

ON_APPLICATION_REQUESTS_EXIT() {    
    if (tthread.joinable()) {
        tthread.request_stop();
        tthread.join(); // Wait for thread to finish
    }
}

DEINITIALIZE_PLUGIN() {
    if (tthread.joinable()) {
        tthread.request_stop();
        tthread.join(); // Wait for thread to finish
    }

    Mocha_DeInitLibrary();
}
