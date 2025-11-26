import { test, Page } from "@playwright/test";
import * as path from "path";
import * as fs from "fs";
import { environments, EnvironmentName } from "../config";
import { exec } from "child_process";

async function loginAndScreenshot(page: Page, envName: EnvironmentName) {
    const env = environments[envName];

    //1 Create folder for environment
    const folderPath = path.join("screenshots", envName);
    if (!fs.existsSync(folderPath)) {
        fs.mkdirSync(folderPath, { recursive: true });
    }

    console.log(`\n🚀 Starting: ${envName.toUpperCase()}`);

    //2 Go to login page
    await page.goto(env.url, { waitUntil: "domcontentloaded", timeout: 120000 });

    //3 Login
    await page.fill("#username", env.username);
    await page.fill("#password", env.password);
    await page.getByText("Login").click();

    //4 Wait for loader to disappear
  
    await page.waitForSelector('.osjs-boot-splash', { state: 'detached', timeout: 60000 });

    // ---------------------------
    // 5️⃣ Wait until dashboards are loaded
    // ---------------------------
    await waitForDashboards(page, 60000);

    // ---------------------------
    // 6️⃣ Wait until specific image is visible
    // ---------------------------
    await page.waitForSelector('div.pd-image-container img.hub-img', {
    state: 'visible',
    timeout: 120000,  // increase timeout if images are large
});

    // 5️⃣ Capture full page screenshot
    const file = path.join(folderPath, "fullpage.png");
    await page.screenshot({ path: file, fullPage: true });

    console.log(`📸 Screenshot saved: ${file}`);


// Absolute path to Python script
const pythonScriptPath = path.resolve(
    "D:\\Playwright_Homepage_Screenshotcomparator\\playwright-image-compare\\python_scripts\\screencomparison.py"
);

// Construct the command
const command = `python "${pythonScriptPath}"`;

console.log("\n🔄 Running Python comparison script...");

exec(command, (error, stdout, stderr) => {
    if (error) {
        console.error(`❌ Error executing Python script: ${error.message}`);
        return;
    }
    if (stderr) {
        console.error(`⚠️ Python stderr: ${stderr}`);
    }
    console.log(`✅ Python stdout:\n${stdout}`);
});

}

test("Run screenshots for TEST and UAT", async ({ page }) => {
     test.setTimeout(180000); // 3 minutes
    await loginAndScreenshot(page, "test");
    await loginAndScreenshot(page, "uat");

    console.log("\n🎉 All screenshots captured successfully!");
});
async function waitForDashboards(page: Page, timeoutMs = 60000) {
    const start = Date.now();
    while (Date.now() - start < timeoutMs) {
        const widgets = await page.locator('#dasboard-viewer-content .oxzion-widget').count();
        if (widgets > 0) return;
        await page.waitForTimeout(1000); // wait 1s and retry
    }
    throw new Error("Dashboards did NOT load within the expected time!");
}