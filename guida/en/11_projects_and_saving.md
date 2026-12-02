# 📁 Projects and saving

### Saving your work

In the sidebar, under **📁 Project**:

1. Type a name in the **Project name** field, for example "p53 western blot March".
2. Press **💾 Save the project**. The browser downloads a file with the **.statlab** extension (usually into the Downloads folder).

The file contains the tables and the settings of **all** the sections: data, normalizations, chosen tests, graph options. The results are not saved as numbers: when you reopen the project, StatLab recomputes them from the data. This way the project stays consistent with future versions of the program.

The .statlab file is an ordinary, readable text file (JSON format): you do not need StatLab to see what it contains.

### Reopening a project

1. In the sidebar, under **Open a saved project (.statlab)**, choose the file.
2. Press **📂 Open this project**.

A green message appears with the name of the file and the date on which it was saved.

### Recent sessions

StatLab automatically saves your work as you go. In the **↩️ Recent sessions (saved automatically)** box you will find the last five sessions, with date and time: if you closed the browser without saving, you can recover your work from there. The automatic sessions are kept in the program's "autosalvataggi" folder, on your computer. For important work, however, always save the project with a name: the oldest automatic sessions are replaced.

### What is not saved

The panels of the 🖼️ Figure section are not saved in the project: when you reopen it, rebuild them with **➕ Add to figure**.

### Exporting the results

- **⬇️ Download results in Excel**, in every analysis tab, saves all the result tables in a single Excel file, one sheet per table. It is the most convenient way to keep the numbers to cite in the methods or to attach the data to a paper.
- Graphs are downloaded as PNG, TIFF, SVG or PDF below each graph.

### Language

The **🌐 Lingua · Language** menu, at the top of the sidebar, changes the language of the interface (English or Italian). StatLab remembers the choice for the next time. Projects do not depend on the language: a project saved in English opens without problems in Italian, and vice versa.

### Where your data are

StatLab works only on your computer. Even though it opens in the browser, no data are sent over the network: the program only accepts connections from your own computer, and the usage statistics of Streamlit (the library it is built on) are turned off.
